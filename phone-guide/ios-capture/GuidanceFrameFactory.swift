import Foundation
import CoreGraphics
import CoreMedia
import CoreVideo

// Controlled diagnostic pair. Allocation backing is the only profile variable.
enum GuidanceBufferProfile: String, CaseIterable {
    case originalARGB
    case sharedARGB
}

struct GuidanceFrameResult {
    let sample: CMSampleBuffer
    let surfaceBacked: Bool
    let pixelFormat: OSType
}

enum GuidanceFrameError: Error {
    // A status of -1 identifies a nil result from an API without an OSStatus.
    case failure(stage: String, status: Int32)
}

enum GuidanceFrameFactory {
    static func make(cgImage: CGImage, profile: GuidanceBufferProfile,
                     presentationTime: CMTime) throws -> GuidanceFrameResult {
        var attributes: [CFString: Any] = [
            kCVPixelBufferCGImageCompatibilityKey: true,
            kCVPixelBufferCGBitmapContextCompatibilityKey: true
        ]
        if profile == .sharedARGB {
            attributes[kCVPixelBufferIOSurfacePropertiesKey] = [String: Any]()
        }

        var allocated: CVPixelBuffer?
        let createStatus = CVPixelBufferCreate(kCFAllocatorDefault,
            cgImage.width, cgImage.height, kCVPixelFormatType_32ARGB,
            attributes as CFDictionary, &allocated)
        guard createStatus == kCVReturnSuccess else {
            throw GuidanceFrameError.failure(stage: "pixel_buffer_create", status: createStatus)
        }
        guard let pixel = allocated else {
            throw GuidanceFrameError.failure(stage: "pixel_buffer_nil", status: -1)
        }
        let surfaceBacked = CVPixelBufferGetIOSurface(pixel) != nil
        let pixelFormat = CVPixelBufferGetPixelFormatType(pixel)
        guard pixelFormat == kCVPixelFormatType_32ARGB else {
            throw GuidanceFrameError.failure(stage: "pixel_format_mismatch", status: -1)
        }
        guard profile != .sharedARGB || surfaceBacked else {
            throw GuidanceFrameError.failure(stage: "requested_iosurface_missing", status: -1)
        }

        let lockStatus = CVPixelBufferLockBaseAddress(pixel, [])
        guard lockStatus == kCVReturnSuccess else {
            throw GuidanceFrameError.failure(stage: "pixel_buffer_lock", status: lockStatus)
        }
        var drawingFailure: GuidanceFrameError?
        if let address = CVPixelBufferGetBaseAddress(pixel) {
            if let context = CGContext(data: address, width: cgImage.width,
                height: cgImage.height, bitsPerComponent: 8,
                bytesPerRow: CVPixelBufferGetBytesPerRow(pixel),
                space: CGColorSpaceCreateDeviceRGB(),
                bitmapInfo: CGImageAlphaInfo.noneSkipFirst.rawValue) {
                context.draw(cgImage, in: CGRect(x: 0, y: 0,
                    width: CGFloat(cgImage.width), height: CGFloat(cgImage.height)))
            } else {
                drawingFailure = .failure(stage: "bitmap_context_nil", status: -1)
            }
        } else {
            drawingFailure = .failure(stage: "pixel_base_address_nil", status: -1)
        }
        // Unlock on every drawing path, and preserve an actual unlock OSStatus.
        let unlockStatus = CVPixelBufferUnlockBaseAddress(pixel, [])
        guard unlockStatus == kCVReturnSuccess else {
            throw GuidanceFrameError.failure(stage: "pixel_buffer_unlock", status: unlockStatus)
        }
        if let drawingFailure { throw drawingFailure }

        var description: CMVideoFormatDescription?
        let formatStatus = CMVideoFormatDescriptionCreateForImageBuffer(
            allocator: kCFAllocatorDefault, imageBuffer: pixel,
            formatDescriptionOut: &description)
        guard formatStatus == noErr else {
            throw GuidanceFrameError.failure(stage: "video_format_create", status: formatStatus)
        }
        guard let format = description else {
            throw GuidanceFrameError.failure(stage: "video_format_nil", status: -1)
        }
        var timing = CMSampleTimingInfo(duration: CMTime(value: 1, timescale: 30),
            presentationTimeStamp: presentationTime, decodeTimeStamp: .invalid)
        var sample: CMSampleBuffer?
        let sampleStatus = CMSampleBufferCreateReadyWithImageBuffer(
            allocator: kCFAllocatorDefault, imageBuffer: pixel,
            formatDescription: format, sampleTiming: &timing,
            sampleBufferOut: &sample)
        guard sampleStatus == noErr else {
            throw GuidanceFrameError.failure(stage: "sample_buffer_create", status: sampleStatus)
        }
        guard let frame = sample, CMSampleBufferIsValid(frame),
              CMSampleBufferDataIsReady(frame) else {
            throw GuidanceFrameError.failure(stage: "sample_buffer_not_ready", status: -1)
        }
        // No DisplayImmediately attachment: timestamps are identical across A/B.
        return GuidanceFrameResult(sample: frame, surfaceBacked: surfaceBacked,
                                   pixelFormat: pixelFormat)
    }
}
