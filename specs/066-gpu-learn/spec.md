# Feature Specification: Style learning on the GPU

**Feature Branch**: `066-gpu-learn`

**Created**: 2026-12-14

**Status**: Draft

**Input**: User description: "tại sao không chạy GPU? … chuyển sang GPU". Learning the sound of a reference video (18 min, `learn sfx ifnation-reborn`) ran for more than 30 minutes on the CPU while the machine has an RTX 5060. The speech-to-text step (`learn transcribe`) failed with "libcublas.so.12 is not found" and only ran after the GPU was hidden from it. The studio's learning tools are installed in a CPU-only form, and the sound separation step is fixed to the CPU in its code.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Learning a reference video uses the GPU (Priority: P1)

The owner learns a reference video's sound and speech on a machine with an NVIDIA GPU. After one install command, the separation of voice, music and effects and the speech-to-text run on the GPU, say so in one line, and finish several times faster, with the same results as on the CPU. On a machine without a usable GPU nothing changes: the same commands run on the CPU as today.

**Why this priority**: it is the whole feature. Learning a full reference (15–20 min) is part of every "make it like this video" job; at CPU speed it blocks the work for most of an hour.

**Independent Test**: on the RTX 5060 machine, run the install command, then `learn transcribe` and `learn sfx` on the ifnation-reborn reference: each prints that it runs on the GPU and finishes; time them against the CPU. On a machine (or a test) with no GPU, the same commands print that they run on the CPU and give the same output as before.

**Acceptance Scenarios**:

1. **Given** a machine with an NVIDIA GPU and the GPU install done, **When** the owner runs `learn sfx` or `learn transcribe`, **Then** the step prints one line naming the GPU it runs on and completes without library errors.
2. **Given** the GPU install done, **When** the GPU cannot be used at run time (driver missing, library fails to load, out of GPU memory), **Then** the step prints why, falls back to the CPU and still completes.
3. **Given** a machine with no NVIDIA GPU, **When** the owner runs the GPU install command, **Then** it refuses with a clear message and leaves the CPU install as it is.
4. **Given** the same reference clip, **When** it is learned on the GPU and on the CPU, **Then** the outputs agree (same detected sound events and word times within small tolerances).
5. **Given** no GPU install, **When** the studio's learning commands run, **Then** they behave exactly as today (CPU).

### Edge Cases

- The GPU is busy rendering a film (Remotion on the GPU) while a learning step starts: the learning step must not break the render; if the GPU has too little free memory it runs on the CPU and says so.
- The machine's GPU is too new for the installed libraries: detected at install time, not mid-run.
- The owner wants the CPU on purpose: one setting or variable forces the CPU.
- The voice check (`voice asr`) uses the same speech model: it gains the GPU too and must keep its results.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The studio MUST offer one optional install step that puts GPU-capable versions of the learning tools' libraries into the studio's tool environment, chosen to match the machine's GPU generation, and refuses on machines without an NVIDIA GPU.
- **FR-002**: Every learning step that runs a neural model (sound separation and sound tagging, speech-to-text, the second shot-cut detector) MUST pick the GPU when it is usable and the CPU otherwise, with no device fixed in the code.
- **FR-003**: Each such step MUST print one line saying which device it runs on, and why when it fell back to the CPU.
- **FR-004**: A failure to load or run on the GPU MUST fall back to the CPU within the same run, never stop the step.
- **FR-005**: The owner MUST be able to force the CPU with one setting or environment variable.
- **FR-006**: Results on the GPU MUST match the CPU's within stated tolerances (event times ±0.05 s, word times ±0.1 s, same event labels for ≥ 95 % of events).
- **FR-007**: Machines without the GPU install MUST behave exactly as before (same commands, same outputs).
- **FR-008**: The studio's automated tests MUST cover device choice and fallback without needing a GPU.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Learning the sound of the 18-minute ifnation-reborn reference takes at most one fifth of the CPU time on the owner's GPU machine.
- **SC-002**: Speech-to-text of the same reference completes on the GPU with no library error.
- **SC-003**: On the same 2-minute clip, GPU and CPU results agree within the FR-006 tolerances.
- **SC-004**: All existing learning tests pass unchanged on a machine without a GPU.

## Assumptions

- The owner's machine: Windows 11 + WSL2, NVIDIA RTX 5060 (Blackwell generation), driver already exposed to WSL (the film renders already use it).
- The larger download (GPU libraries, a few GB) is acceptable for an optional install.
- macOS machines keep today's behaviour; Apple GPUs are out of scope.
- Rendering films on the GPU (Remotion, Chrome) is out of scope; it already works.
- No paid service is involved.
