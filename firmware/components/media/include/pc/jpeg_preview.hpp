#pragma once
#include "pc/board.hpp"
#include <atomic>
#include <cstddef>
#include <cstdint>
#include <memory>
#include <string_view>

namespace pc {
enum class JpegPreviewError {None,Unsupported,Invalid,Cancelled,TimedOut,OutOfMemory,ResourceLimit};
struct JpegPreviewResult {Status status=Status::Invalid;JpegPreviewError error=JpegPreviewError::Invalid;};
struct JpegPreviewLimits {
    uint16_t max_width=320,max_height=240;
    std::size_t max_input_bytes=2*1024*1024;
    uint64_t max_source_pixels=16ull*1024*1024;
    uint32_t max_decode_ms=2000;
};
struct JpegPreview {
    std::unique_ptr<uint16_t[]> pixels;
    uint16_t width=0,height=0;
    uint32_t source_width=0,source_height=0;
    std::size_t pixel_count=0;
};
// Baseline JPEG only. Numeric native RGB565; no display, camera or I/O driver.
// Input stays immutable for the call. Every failure clears output, including
// partially decoded pixels. Caller publishes only Status::Ok images.
// Optional pause is a bounded, nonthrowing scheduler yield every 16 output
// tiles. Cancellation/deadlines are cooperative, including after that callback.
JpegPreviewResult decode_jpeg_preview(std::string_view,JpegPreview &,
    JpegPreviewLimits limits={},const std::atomic<bool> *cancel=nullptr,void (*pause)()=nullptr);
const char *jpeg_preview_error_name(JpegPreviewError);
} // namespace pc
