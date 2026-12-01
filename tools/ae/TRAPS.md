# TRAPS: sổ bẫy cho phim After Effects và Blender (specs/045)

Đọc sổ này **trước Board** và **trước khi làm chuyển động** (FR-025). Mỗi bẫy có:
- `Nhận ra:` thấy bẫy ở đâu
- `Tránh:` cách làm đúng
- `Mục:` mục chấm của Board (`perspective`, `float_or_shadow`, `hands_face_hero`, `continuity`, `same_size_angle`, `our_character`, `read_1s`, `light_source`, `depth`, `enough_objects`, `little_text`) hoặc `motion` hay `sound`
- `Nhóm:` hình, chuyển động hoặc âm thanh. Bẫy nhóm "hình" được `board check` thêm vào bản chấm thành mục nhắc.
- `Gặp lần đầu:` phim đầu tiên dính bẫy

Gặp bẫy mới thì ghi thêm sau mỗi phim, theo đúng mẫu trên. Phần lớn bẫy học từ cách làm của kit What If (chỉ học cách làm, không lấy dáng vẻ) và từ bài học charisma-30.

## dark-limbs: Tay chân tối biến mất trên nền tối
Nhận ra: ở ảnh Board, tay áo màu xanh đậm trên tường xanh đậm không còn thấy dáng tay.
Tránh: tay chân sáng hơn nền một bậc, có viền tối; đổi màu tường của cảnh, không đổi màu nhân vật đã duyệt.
Mục: hands_face_hero
Nhóm: hình
Gặp lần đầu: whatif-dark

## no-legs-no-shadow: Đồ đạc không chân, không bóng tiếp xúc
Nhận ra: bàn, ghế, tủ hoặc người như lơ lửng; không có vệt bóng hình elip ở chỗ chạm sàn.
Tránh: mọi vật đứng có chân chạm sàn và bóng tiếp xúc. Ở Blender dùng sàn nhận bóng (shadow catcher), ở AE dùng `shadowAt` của persp.jsx.
Mục: float_or_shadow
Nhóm: hình
Gặp lần đầu: whatif-dark

## crop-loses-midground: Nhân vật cảnh giữa bị cắt khỏi khung hẹp
Nhận ra: cảnh rộng thì đủ người, nhưng shot cận cùng bối cảnh mất người đứng giữa.
Tránh: xếp người cảnh giữa nằm trong khung của mọi shot dùng bối cảnh đó; kiểm bằng khung máy đã chọn ở Board, không kiểm bằng khung rộng.
Mục: continuity
Nhóm: hình
Gặp lần đầu: whatif-dark

## far-hand-raised: Giơ nhầm tay xa
Nhận ra: nhân vật quay nghiêng mà tay giơ lên lại là tay bị thân che, nên không đọc được cử chỉ.
Tránh: tay làm động tác là tay gần máy; đổi phía quay mặt nếu cần.
Mục: hands_face_hero
Nhóm: hình
Gặp lần đầu: whatif-dark

## ots-small-foreground: Qua vai mà tiền cảnh nhỏ
Nhận ra: shot qua vai nhưng vai và đầu tiền cảnh nhỏ, sắc nét, nên trông như hai người đứng cạnh nhau.
Tránh: người tiền cảnh chiếm khoảng 1/3 khung, tối và mờ; đây cũng là cách có chiều sâu ở khoảng 1/3 số shot.
Mục: depth
Nhóm: hình
Gặp lần đầu: whatif-dark

## character-drift: Nhân vật trôi khỏi bản đã duyệt
Nhận ra: mũ, tóc, màu áo khác bảng mẫu Cast, hoặc giống nhân vật nổi tiếng của người khác.
Tránh: chỉ vẽ nhân vật bằng `CU.char("<id>")` từ rig đã duyệt; không vẽ tay một bản thứ hai; đổi gì thì quay lại Cast.
Mục: our_character
Nhóm: hình
Gặp lần đầu: whatif-dark

## prop-reads-as-hand: Đồ vật cạnh tay bị đọc thành tay
Nhận ra: thước, bút hoặc cán chổi nằm đúng chỗ cánh tay đi vào khung, nên người xem thấy cánh tay lạ.
Tránh: để đồ vật lệch khỏi đường tay vào khung; tay đi vào từ phía nhân vật đang đứng.
Mục: hands_face_hero
Nhóm: hình
Gặp lần đầu: whatif-copy-paste

## bright-prop-beats-face: Đồ sáng tranh với mặt
Nhận ra: tủ lạnh, cửa sổ hoặc tờ giấy sáng ngang mặt nhân vật, nên mắt người xem bị kéo đi.
Tránh: đồ vật tối hơn mặt một bậc; chỗ sáng nhất khung là mặt hoặc thứ đang được kể.
Mục: hands_face_hero
Nhóm: hình
Gặp lần đầu: whatif-copy-paste

## light-without-source: Ánh sáng không có nguồn
Nhận ra: vệt sáng trên tường hoặc sàn mà không thấy cửa sổ, đèn hay màn hình nào gây ra.
Tránh: mỗi đèn Blender gắn với một vật phát sáng nhìn thấy hoặc đoán được (cửa sổ, đèn bàn, màn hình); `blender check` báo đèn không có vật phát.
Mục: light_source
Nhóm: hình
Gặp lần đầu: charisma-30

## empty-set: Bối cảnh trống
Nhận ra: cảnh rộng chỉ có vài món đồ, trông như sân khấu tập.
Tránh: cảnh rộng có từ 20 đồ vật trở lên, mỗi món có bóng tiếp xúc; thêm đồ nhỏ theo câu chuyện (cốc, sách, dây điện).
Mục: enough_objects
Nhóm: hình
Gặp lần đầu: charisma-30

## repeated-framing: Hai shot liền kề cùng cỡ, cùng góc
Nhận ra: cắt từ cận sang cận cùng góc máy, trông như hình bị giật.
Tránh: đổi cỡ cảnh ít nhất một bậc hoặc đổi góc máy rõ ràng; Board tự chặn khi `shot_plan` ghi cùng cỡ và cùng góc.
Mục: same_size_angle
Nhóm: hình
Gặp lần đầu: charisma-30

## walk-direction-flip: Hướng đi đảo qua cú cắt
Nhận ra: shot trước đi sang phải, shot sau cùng hành trình lại đi sang trái.
Tránh: xem các khung liên tiếp quanh mọi cú cắt; giữ hướng, giữ đồ trên tay và giữ hành động nối tiếp.
Mục: continuity
Nhóm: hình
Gặp lần đầu: charisma-30

## text-heavy-frame: Khung nhiều chữ
Nhận ra: nhiều hơn 2 lớp chữ trong một shot, người xem phải đọc thay vì xem.
Tránh: chữ chỉ cho số liệu hoặc tên; kể bằng hành động của nhân vật.
Mục: little_text
Nhóm: hình
Gặp lần đầu: anthropic-ipo-15

## hold-too-long: Giữ hình đứng yên quá lâu
Nhận ra: `qc motion` báo shot yếu (dưới 1,5) hoặc khung đứng yên vượt 2 %; nhân vật đứng im mà máy cũng đứng.
Tránh: mỗi shot có một hành động mạnh cộng sống nhỏ (thở, chớp, liếc qua `CU.crowd`), máy có lớp trôi tay cầm và kiểu đẩy chạy ngay.
Mục: motion
Nhóm: chuyển động
Gặp lần đầu: snowed-in-v2

## face-morph: Biểu cảm chuyển mềm thay vì đổi
Nhận ra: mặt đi qua một khung lai giữa hai biểu cảm, trông méo.
Tránh: đổi mặt qua chớp mắt bằng `CU.faceSwap` (2 khung nhắm quanh mốc đổi).
Mục: motion
Nhóm: chuyển động
Gặp lần đầu: whatif-dark

## random-motion: Chuyển động ngẫu nhiên không tất định
Nhận ra: dựng lại hai lần cho ra khung khác nhau, hoặc dùng `wiggle()` hay `random()` không có hạt giống.
Tránh: mọi chuyển động suy ra từ thời gian của shot và một hạt giống (`CU.camFloat`, `CU.crowd`), rồi bake thành khoá.
Mục: motion
Nhóm: chuyển động
Gặp lần đầu: whatif-dark

## exposed-edge-float: Trôi tay cầm làm lộ mép nền
Nhận ra: `CHECK camera … exposed frame edge` hoặc thấy góc trống ở khung zoom thấp khi bật lớp trôi.
Tránh: dựng plate dư mép theo `overscan` của camblock; giảm `float.amp` khi phương án báo lộ mép.
Mục: motion
Nhóm: chuyển động
Gặp lần đầu: charisma-30

## hit-on-word: Tiếng minh họa đè lên từ
Nhận ra: tiếng "bụp" nằm ngay trên từ nó minh họa nên từ bị lấp.
Tránh: đặt tiếng 4–6 khung sau khi từ kết thúc (`offset_frames`); không có khoảng lặng thì chọn mốc khác, không đặt đè.
Mục: sound
Nhóm: âm thanh
Gặp lần đầu: whatif-dark

## bed-buries-voice: Nền nhạc lấp giọng
Nhận ra: `sound check` báo từ có giọng hơn tiếng và nhạc dưới 3 dB.
Tránh: hạ nền dưới câu quan trọng; một tiếng có đuôi dài thì cắt ngắn trước từ kế tiếp.
Mục: sound
Nhóm: âm thanh
Gặp lần đầu: whatif-dark
