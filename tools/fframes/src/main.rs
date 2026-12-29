//! studio-ff: draws the SVG frames of a Remotion film on the GPU with fframes (specs/082, contracts/ffjob.md).
//!   studio-ff probe              → {"gpu", "type", "vulkan"}; exit 3 when no GPU
//!   studio-ff encoders           → {"nvenc", "x264", "openh264"}: what the loaded FFmpeg has (no GPU needed)
//!   studio-ff run <job.json>     → one H.264 clip per clip of the job (or one PNG still)
//! The video encoder is NVENC by default (specs/083 research R1: the LGPL FFmpeg the app ships has no libx264);
//! "encoder": "x264" is for a hand build linked to a GPL FFmpeg (spec 082).
//! "encoder": "png" writes each clip as lossless PNG frames in a .mov: a batch of stills (specs/084).
//! A clip's "images" (specs/085: background plates) are decoded before the clip and dropped after it; a bad one is exit 2.
//! Frame n is read from <frames>\f<n:06>.svg.gz. JSON lines on stdout, logs on stderr.
use ash::vk;
use fframes::media::ImageData;
use fframes::{AudioMap, DynamicMediaProvider, EncoderOptions, FFramesContext, Frame, RawFontData, RenderOptions, Svgr, Video};
use fframes_skia_renderer::{SkiaFFramesRenderer, SkiaPipelineConfig, vulkan::SkiaVulkanCtx};
use serde::Deserialize;
use serde_json::json;
use std::{io::Read, path::{Path, PathBuf}, process::ExitCode, sync::Arc, time::Instant};

#[derive(Deserialize)]
struct Clip { name: String, from: usize, to: usize, out: String, #[serde(default)] images: Vec<Image> }

/// A picture a clip's frames show: `name` is the exact href in the SVG.
#[derive(Deserialize)]
struct Image { name: String, path: String }

/// Why a job stopped: the message, the frame, and the image that could not be read (exit 2: trying again is no use).
struct Fault { msg: String, frame: Option<usize>, image: Option<String> }
impl From<(String, Option<usize>)> for Fault {
    fn from((msg, frame): (String, Option<usize>)) -> Self { Fault { msg, frame, image: None } }
}

#[derive(Deserialize)]
struct Still { frame: usize, out: String }

#[derive(Deserialize)]
struct Job {
    width: usize, height: usize, fps: usize, frames: String, fonts: String,
    #[serde(default = "crf")] crf: u32,
    #[serde(default = "preset")] preset: String,
    #[serde(default = "nvenc")] encoder: String,
    #[serde(default = "cq")] cq: u32,
    #[serde(default = "one")] scale: f64,
    #[serde(default)] total: usize,
    #[serde(default)] clips: Vec<Clip>,
    #[serde(default)] still: Option<Still>,
}
fn crf() -> u32 { 16 }
fn preset() -> String { "medium".into() }
fn nvenc() -> String { "nvenc".into() }
fn cq() -> u32 { 19 }

/// Whether this FFmpeg has the encoder (compiled in; the GPU itself is checked when it opens).
fn has_encoder(name: &str) -> bool {
    let c = std::ffi::CString::new(name).unwrap();
    !unsafe { fframes::ffmpeg_sys_fframes::avcodec_find_encoder_by_name(c.as_ptr()) }.is_null()
}

/// The libav encoder and its options for the job (research R1). Every part of a film gets the same options, so
/// `splice.py` copies a fixed part without re-encoding.
fn encoder_of(job: &Job) -> Result<(&'static str, Vec<(String, String)>), String> {
    match job.encoder.as_str() {
        "nvenc" => Ok(("h264_nvenc", vec![
            ("preset".into(), "p5".into()), ("tune".into(), "hq".into()), ("rc".into(), "vbr".into()),
            ("cq".into(), job.cq.to_string()), ("b".into(), "0".into()), ("profile".into(), "high".into()),
            ("bf".into(), "2".into()), ("spatial-aq".into(), "1".into()), ("g".into(), (job.fps * 2).to_string()),
        ])),
        "x264" => Ok(("libx264", vec![("crf".into(), job.crf.to_string()), ("preset".into(), job.preset.clone())])),
        "png" => Ok(("png", vec![("compression_level".into(), "1".into())])),          // specs/084: a batch of lossless stills, one PNG per frame in a .mov
        e => Err(format!("unknown encoder \"{e}\" (nvenc, x264 or png)")),
    }
}
fn one() -> f64 { 1.0 }

fn say(v: serde_json::Value) { println!("{v}"); }

fn fail(msg: impl Into<String>, frame: Option<usize>, code: u8) -> ExitCode {
    say(json!({"error": msg.into(), "frame": frame}));
    ExitCode::from(code)
}

/// The first Vulkan device: the one fframes's Vulkan context takes. Only a real GPU is accepted (GPU-only rule).
fn probe() -> Result<(String, String, String), String> {
    if let Ok(fake) = std::env::var("STUDIO_FF_FAKE_DEVICE") {
        return match fake.as_str() {
            "none" => Err("no Vulkan device".into()),
            "cpu" => Ok(("llvmpipe".into(), "cpu".into(), "1.3".into())),
            _ => Ok((fake, "discrete".into(), "1.4".into())),
        };
    }
    let entry = unsafe { ash::Entry::load() }.map_err(|e| format!("no Vulkan loader: {e}"))?;
    let app = vk::ApplicationInfo::default().api_version(vk::make_api_version(0, 1, 1, 0));
    let info = vk::InstanceCreateInfo::default().application_info(&app);
    let inst = unsafe { entry.create_instance(&info, None) }.map_err(|e| format!("no Vulkan instance: {e}"))?;
    let devs = unsafe { inst.enumerate_physical_devices() }.map_err(|e| format!("no Vulkan device: {e}"))?;
    let out = devs.first().map(|d| {
        let p = unsafe { inst.get_physical_device_properties(*d) };
        let name = p.device_name_as_c_str().map(|c| c.to_string_lossy().into_owned()).unwrap_or_default();
        let kind = match p.device_type {
            vk::PhysicalDeviceType::DISCRETE_GPU => "discrete",
            vk::PhysicalDeviceType::INTEGRATED_GPU => "integrated",
            vk::PhysicalDeviceType::VIRTUAL_GPU => "virtual",
            vk::PhysicalDeviceType::CPU => "cpu",
            _ => "other",
        };
        let v = p.api_version;
        (name, kind.to_string(), format!("{}.{}.{}", vk::api_version_major(v), vk::api_version_minor(v), vk::api_version_patch(v)))
    });
    unsafe { inst.destroy_instance(None) };
    out.ok_or_else(|| "no Vulkan device".into())
}

fn is_gpu(kind: &str) -> bool { kind == "discrete" || kind == "integrated" }

/// One film at one size: W, H and FPS are constants of fframes's Video trait.
struct Frames<'j, const W: usize, const H: usize, const FPS: usize> { dir: &'j Path, total: usize }

impl<const W: usize, const H: usize, const FPS: usize> std::fmt::Debug for Frames<'_, W, H, FPS> {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result { write!(f, "Frames({W}x{H}@{FPS})") }
}

fn read_frame(dir: &Path, n: usize) -> Result<String, String> {
    let p = dir.join(format!("f{n:06}.svg.gz"));
    let f = std::fs::File::open(&p).map_err(|e| format!("frame {n}: {}: {e}", p.display()))?;
    let mut s = String::new();
    flate2::read::GzDecoder::new(f).read_to_string(&mut s).map_err(|e| format!("frame {n}: {e}"))?;
    Ok(s)
}

impl<const W: usize, const H: usize, const FPS: usize> Video for Frames<'_, W, H, FPS> {
    const FPS: usize = FPS;
    const WIDTH: usize = W;
    const HEIGHT: usize = H;
    fn duration(&self) -> fframes::Duration<'_> { fframes::Duration::Frames(self.total) }
    fn audio(&self) -> AudioMap<'_> { AudioMap::none() }
    fn render_frame<'a>(&'a self, frame: Frame, _ctx: &FFramesContext<'a, '_>) -> Svgr<'a> {
        let value = match read_frame(self.dir, frame.index as usize) {
            Ok(s) => s,
            Err(e) => {
                // fframes has no error path out of render_frame: report the frame and stop the process
                say(json!({"error": e, "frame": frame.index}));
                std::process::exit(1);
            }
        };
        Svgr { value, marker: std::marker::PhantomData }
    }
}

fn fonts(dir: &Path) -> Result<DynamicMediaProvider<'static>, String> {
    let mut m = DynamicMediaProvider::default();
    let rd = std::fs::read_dir(dir).map_err(|e| format!("fonts folder {}: {e}", dir.display()))?;
    for e in rd.flatten() {
        let p = e.path();
        let ext = p.extension().and_then(|x| x.to_str()).unwrap_or("").to_ascii_lowercase();
        if ext == "ttf" || ext == "otf" {
            let data = std::fs::read(&p).map_err(|e| format!("{}: {e}", p.display()))?;
            m = m.with_font(RawFontData { file_name: p.file_name().unwrap().to_string_lossy().into_owned(), data: Arc::new(data) });
        }
    }
    Ok(m)
}

/// The fonts plus the clip's images, decoded to RGBA on all cores. Only the pixels are kept, not the files' bytes.
fn with_images(fonts_dir: &Path, images: &[Image]) -> Result<DynamicMediaProvider<'static>, Fault> {
    let mut m = fonts(fonts_dir).map_err(|e| (e, None))?;
    let n = std::thread::available_parallelism().map(|x| x.get()).unwrap_or(4).min(images.len().max(1));
    let decode = |im: &Image| -> Result<ImageData<'static>, Fault> {
        let bad = |e: String| Fault { msg: format!("image {}: {e}", im.name), frame: None, image: Some(im.name.clone()) };
        let bytes = std::fs::read(&im.path).map_err(|e| bad(e.to_string()))?;
        let d = ImageData::new_from_bytes(&im.name, &bytes).map_err(|e| bad(format!("{e:?}")))?;
        Ok(ImageData::new_from_raw_data(d.image.clone(), im.name.clone(), d.metadata.clone()))
    };
    let decode = &decode;
    let done: Vec<Vec<Result<ImageData<'static>, Fault>>> = std::thread::scope(|s| {
        let hs: Vec<_> = (0..n).map(|k| s.spawn(move || images.iter().skip(k).step_by(n).map(decode).collect::<Vec<_>>())).collect();
        hs.into_iter().map(|h| h.join().expect("an image thread stopped")).collect()
    });
    for d in done.into_iter().flatten() {
        let d = d?;
        m = m.with_image(d.filename.clone(), d);
    }
    Ok(m)
}

/// The render options with one set of media: a clip with its own images gets its own.
fn options<'a>(job: &Job, media: &'a DynamicMediaProvider<'static>, enc: &'static str, params: &'a [(&'a str, &'a str)],
               tmp: &'a PathBuf) -> RenderOptions<'a, 'a> {
    let mut opts = RenderOptions {
        media: Some(media),
        logger: fframes::FFramesLoggerVariant::Silent,
        load_system_fonts: false,
        default_font: "Bricolage Grotesque",
        tmp_files_directory: Some(tmp),
        scale_resolution: job.scale,
        video_encoder_options: EncoderOptions {
            preferred_encoder: Some(enc),
            color_matrix: fframes::pix_fmt::YuvMatrix::Bt709,
            codec_params: Some(params),
            ..Default::default()
        },
        ..Default::default()
    };
    if enc == "png" {
        opts.video_encoder_options.pixel_format = fframes::ffmpeg_sys_fframes::AVPixelFormat::AV_PIX_FMT_RGB24;
    }
    opts
}

fn run_sized<const W: usize, const H: usize, const FPS: usize>(job: &Job, gpu: &SkiaVulkanCtx) -> Result<(), Fault> {
    let dir = PathBuf::from(&job.frames);
    let media = fonts(Path::new(&job.fonts)).map_err(|e| (e, None))?;
    let total = job.total.max(job.clips.iter().map(|c| c.to + 1).max().unwrap_or(0))
        .max(job.still.as_ref().map(|s| s.frame + 1).unwrap_or(0));
    let video = Frames::<W, H, FPS> { dir: &dir, total };
    let (enc, params) = encoder_of(job).map_err(|e| (e, None))?;
    if job.still.is_none() && !has_encoder(enc) {
        return Err((format!("this FFmpeg has no {enc} encoder"), None).into());
    }
    let params: Vec<(&str, &str)> = params.iter().map(|(k, v)| (k.as_str(), v.as_str())).collect();
    let tmp = std::env::temp_dir().join("studio-ff");
    let mut opts = options(job, &media, enc, &params, &tmp);
    if let Some(st) = &job.still {
        // a lossless still: PNG frames in a .mov (fframes picks the codec by extension); WSL cuts the PNG out
        opts.frame_range = Some(st.frame..st.frame + 1);
        opts.video_encoder_options.preferred_encoder = Some("png");
        opts.video_encoder_options.codec_params = None;
        opts.video_encoder_options.pixel_format = fframes::ffmpeg_sys_fframes::AVPixelFormat::AV_PIX_FMT_RGB24;
        let t = Instant::now();
        fframes::render(&st.out, &video, SkiaFFramesRenderer::new(SkiaPipelineConfig::default(), gpu), &opts)
            .map_err(|e| (format!("still {}: {e}", st.frame), Some(st.frame)))?;
        say(json!({"done": st.out, "frames": 1, "seconds": t.elapsed().as_secs_f64()}));
        return Ok(());
    }
    for c in &job.clips {
        if c.to < c.from {
            return Err((format!("clip {}: to < from", c.name), Some(c.from)).into());
        }
        let t = Instant::now();
        let own = if c.images.is_empty() { None } else { Some(with_images(Path::new(&job.fonts), &c.images)?) };   // dropped with the clip
        let mut opts = options(job, own.as_ref().unwrap_or(&media), enc, &params, &tmp);
        opts.frame_range = Some(c.from..c.to + 1);
        fframes::render(&c.out, &video, SkiaFFramesRenderer::new(SkiaPipelineConfig::default(), gpu), &opts)
            .map_err(|e| (format!("clip {}: {e}", c.name), Some(c.from)))?;
        say(json!({"done": c.out, "frames": c.to - c.from + 1, "seconds": t.elapsed().as_secs_f64()}));
    }
    Ok(())
}

fn run(path: &str) -> ExitCode {
    let job: Job = match std::fs::read_to_string(path).map_err(|e| e.to_string()).and_then(|s| serde_json::from_str(&s).map_err(|e| e.to_string())) {
        Ok(j) => j,
        Err(e) => return fail(format!("job {path}: {e}"), None, 2),
    };
    let (name, kind, _) = match probe() {
        Ok(p) => p,
        Err(e) => return fail(e, None, 3),
    };
    if !is_gpu(&kind) {
        return fail(format!("the Vulkan device is not a GPU: {name} ({kind})"), None, 3);
    }
    say(json!({"gpu": name, "type": kind}));
    let gpu = match SkiaVulkanCtx::new(job.width, job.height) {
        Ok(g) => g,
        Err(e) => return fail(format!("Vulkan context: {e}"), None, 3),
    };
    let r = match (job.width, job.height, job.fps) {
        (1920, 1080, 30) => run_sized::<1920, 1080, 30>(&job, &gpu),
        (1080, 1920, 30) => run_sized::<1080, 1920, 30>(&job, &gpu),
        (1920, 1080, 24) => run_sized::<1920, 1080, 24>(&job, &gpu),
        (1920, 1080, 25) => run_sized::<1920, 1080, 25>(&job, &gpu),
        (1080, 1920, 25) => run_sized::<1080, 1920, 25>(&job, &gpu),
        (1920, 1080, 60) => run_sized::<1920, 1080, 60>(&job, &gpu),
        (w, h, f) => return fail(format!("size {w}x{h} at {f} fps is not built in"), None, 2),
    };
    match r {
        Ok(()) => { say(json!({"ok": true})); ExitCode::SUCCESS }
        Err(e) => {
            say(json!({"error": e.msg, "frame": e.frame, "image": e.image}));
            ExitCode::from(if e.image.is_some() { 2 } else { 1 })
        }
    }
}

fn main() -> ExitCode {
    let args: Vec<String> = std::env::args().collect();
    match args.get(1).map(String::as_str) {
        Some("probe") => match probe() {
            Ok((name, kind, v)) => {
                say(json!({"gpu": name, "type": kind, "vulkan": v, "nvenc": has_encoder("h264_nvenc"), "x264": has_encoder("libx264")}));
                if is_gpu(&kind) { ExitCode::SUCCESS } else { ExitCode::from(3) }
            }
            Err(e) => fail(e, None, 3),
        },
        Some("encoders") => {        // no GPU needed: what the FFmpeg next to the program can encode (CI licence check)
            say(json!({"nvenc": has_encoder("h264_nvenc"), "x264": has_encoder("libx264"), "openh264": has_encoder("libopenh264")}));
            ExitCode::SUCCESS
        }
        Some("run") if args.len() > 2 => run(&args[2]),
        _ => { eprintln!("usage: studio-ff probe | studio-ff encoders | studio-ff run <job.json>"); ExitCode::from(2) }
    }
}
