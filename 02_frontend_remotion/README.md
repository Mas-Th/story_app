# 02 · Remotion, Three.js và kết xuất

`npm run dev -- --no-open --ipv4` mở Studio ở 127.0.0.1:3000. MyComp mặc định xem thử 2 cảnh không lời. Plate dựng một ảnh tĩnh không tiêu đề. Khi đã chạy job, có thể xem chính timeline đã tạo từ thư mục 02 bằng lệnh dưới đây sau khi dừng Studio cũ.

```bash
npm run dev -- --ipv4 --props=output/mien-suong/timeline.json
```

```mermaid
flowchart LR
    A[01 VIDEO_CONFIG] --> B[10 RENDER_ENGINE]
    B --> C[03 SCENE_ENGINE]
    C --> D[05 ANIMATION_ENGINE]
    D --> E[06 CINEMATIC_ENGINE]
    E --> F[04 ELEMENT_ENGINE]
    G[02 ASSET_MANAGER] --> F
    C --> H[07 VFX_ENGINE]
    C --> I[08 AUDIO_ENGINE]
    G --> I
    C --> J[09 POST_PRODUCTION]
```

| src/remotion/ | Nơi thay đổi |
|---|---|
| 01_VIDEO_CONFIG | Kiểu, kích thước, fps, demo và thời lượng |
| 02_ASSET_MANAGER | Kiểm tra đường dẫn asset cục bộ trước staticFile |
| 03_SCENE_ENGINE | Ghép các lớp tại khung hình hiện tại |
| 04_ELEMENT_ENGINE | Ảnh, núi SVG hoặc khối Three.js trong ThreeCanvas |
| 05_ANIMATION_ENGINE | Tiến độ từ 0 đến 1 và easing |
| 06_CINEMATIC_ENGINE | Pan và zoom theo preset đã kiểm tra |
| 07_VFX_ENGINE | Lớp ánh sáng và tương phản |
| 08_AUDIO_ENGINE | Phát WAV từ đầu cảnh |
| 09_POST_PRODUCTION | Chữ, phụ đề chia trang theo thời lượng và thanh tiến trình |
| 10_RENDER_ENGINE | Ghép tuần tự bằng Series |

## Ranh giới

- [Timeline v1](../07_tai_lieu_va_quy_trinh_agent/contracts/timeline.v1.json) do CLI tạo. Props demo nội bộ cho phép audio null. Không gọi mạng hoặc suy luận TTS trong lúc vẽ frame. Client trong src/api dùng khi xây giao diện tạo lời.
- `public/asset/<id>/` chứa JPG và WAV dùng trong Studio. Không đặt thông tin nhạy cảm tại đây. `output/<id>/` chứa file dựng và checkpoint. Mỗi id có một bản kết quả hiện hành.
- 1280 × 720, 30 fps. Frame của mỗi cảnh tính từ 0. Chuyển động 3D dùng thời gian theo frame, không dùng đồng hồ, useFrame hoặc số ngẫu nhiên. CLI dùng swangle trên CPU, concurrency 1. Cảnh 2D không tạo WebGL context. Phụ đề chia đều theo thời gian, chưa căn từng từ.
- `studio-local.cjs` giới hạn Studio trên loopback bằng API nội bộ của Remotion 4.0.550. Khi nâng cấp cần kiểm tra cổng thực tế, phiên bản @remotion/three và kết xuất thử cảnh 3D.

## Phát hành MP4

Mỗi id sở hữu `versions/v001.mp4`, `versions/v001.json`, các số tăng dần, và bản sao độc lập `final.mp4`. Chỉ dùng CLI chung để cập nhật bản hiện hành. [Quy tắc phiên bản](../07_tai_lieu_va_quy_trinh_agent/README.md#phiên-bản).

Riêng `films/NguyetLau.tsx` dùng 5 luồng Remotion, 5.400 frame và âm thanh do 12 phối riêng. Lệnh `npm run lint` kiểm tra TypeScript cả thư mục films. Preview MyComp trong Studio là bố cục chung, không thay thế bản dựng riêng của Nguyệt Lâu.
