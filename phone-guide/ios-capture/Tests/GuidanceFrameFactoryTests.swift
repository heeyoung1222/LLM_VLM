import XCTest
import Foundation
import CoreGraphics
import CoreMedia
import CoreVideo
@testable import PhoneGuideCapture

// These simulator checks validate raster/sample construction only. They do not
// establish that a real iPhone displays the image in Picture in Picture.
final class GuidanceFrameFactoryTests: XCTestCase {
    private let width = 67 // Deliberately not an alignment-friendly width.
    private let height = 49

    private func testCard() throws -> CGImage {
        // Input bytes have explicit RGBA ordering and four asymmetric corners.
        // Testing output bytes catches swapped channels, vertical inversion and
        // use of width*4 instead of the actual output row stride.
        var bytes = [UInt8](repeating: 255, count: width * height * 4)
        for y in 0..<height {
            for x in 0..<width {
                let rgb: [UInt8]
                switch (x < width / 2, y < height / 2) {
                case (true, true): rgb = [255, 0, 0]
                case (false, true): rgb = [0, 255, 0]
                case (true, false): rgb = [0, 0, 255]
                case (false, false): rgb = [255, 255, 255]
                }
                let offset = (y * width + x) * 4
                bytes[offset] = rgb[0]
                bytes[offset + 1] = rgb[1]
                bytes[offset + 2] = rgb[2]
            }
        }
        let provider = try XCTUnwrap(CGDataProvider(data: Data(bytes) as CFData))
        let colorSpace = try XCTUnwrap(CGColorSpace(name: CGColorSpace.sRGB))
        let bitmapInfo = CGBitmapInfo.byteOrder32Big.union(
            CGBitmapInfo(rawValue: CGImageAlphaInfo.premultipliedLast.rawValue))
        return try XCTUnwrap(CGImage(width: width, height: height,
            bitsPerComponent: 8, bitsPerPixel: 32, bytesPerRow: width * 4,
            space: colorSpace, bitmapInfo: bitmapInfo, provider: provider,
            decode: nil, shouldInterpolate: false, intent: .defaultIntent))
    }

    private func makeFrame(_ image: CGImage, profile: GuidanceBufferProfile,
                           time: CMTime) throws -> GuidanceFrameResult {
        do {
            return try GuidanceFrameFactory.make(cgImage: image, profile: profile,
                                                  presentationTime: time)
        } catch {
            // Fixed diagnostic values only; no screenshots, paths or tokens.
            print("GUIDANCE_FRAME_FAILURE profile=\(profile.rawValue) error=\(String(reflecting: error))")
            throw error
        }
    }

    private func assertFrameContract(profile: GuidanceBufferProfile,
                                     requiresSurface: Bool) throws {
        let image = try testCard()
        let timestamp = CMTime(value: 12345, timescale: 1000)
        let result = try makeFrame(image, profile: profile, time: timestamp)
        let sample = result.sample
        XCTAssertTrue(CMSampleBufferIsValid(sample))
        XCTAssertTrue(CMSampleBufferDataIsReady(sample))
        XCTAssertEqual(CMSampleBufferGetNumSamples(sample), 1)
        XCTAssertEqual(CMTimeCompare(CMSampleBufferGetPresentationTimeStamp(sample), timestamp), 0)
        XCTAssertEqual(CMTimeCompare(CMSampleBufferGetDuration(sample), CMTime(value: 1, timescale: 30)), 0)
        XCTAssertFalse(CMSampleBufferGetDecodeTimeStamp(sample).isValid)

        // This is an uncompressed image-backed sample, not a codec byte stream.
        let pixel = try XCTUnwrap(CMSampleBufferGetImageBuffer(sample))
        XCTAssertNil(CMSampleBufferGetDataBuffer(sample))
        XCTAssertFalse(CVPixelBufferIsPlanar(pixel))
        XCTAssertEqual(result.pixelFormat, kCVPixelFormatType_32ARGB)
        XCTAssertEqual(CVPixelBufferGetPixelFormatType(pixel), kCVPixelFormatType_32ARGB)
        XCTAssertEqual(CVPixelBufferGetWidth(pixel), width)
        XCTAssertEqual(CVPixelBufferGetHeight(pixel), height)

        let format = try XCTUnwrap(CMSampleBufferGetFormatDescription(sample))
        XCTAssertEqual(CMFormatDescriptionGetMediaType(format), kCMMediaType_Video)
        XCTAssertEqual(CMFormatDescriptionGetMediaSubType(format), kCVPixelFormatType_32ARGB)
        let dimensions = CMVideoFormatDescriptionGetDimensions(format)
        XCTAssertEqual(dimensions.width, Int32(width))
        XCTAssertEqual(dimensions.height, Int32(height))

        let actualSurface = CVPixelBufferGetIOSurface(pixel) != nil
        XCTAssertEqual(result.surfaceBacked, actualSurface)
        print("GUIDANCE_FRAME_BACKING profile=\(profile.rawValue) surface=\(actualSurface)")
        if requiresSurface {
            XCTAssertTrue(actualSurface, "The shared allocation must actually be IOSurface-backed")
        }
        // Do not require the original allocation to be unbacked: the platform
        // may choose backing even when the caller did not explicitly request it.

        if let attachments = CMSampleBufferGetSampleAttachmentsArray(sample, createIfNecessary: false),
           CFArrayGetCount(attachments) > 0 {
            let dictionary = unsafeBitCast(CFArrayGetValueAtIndex(attachments, 0), to: CFDictionary.self)
            XCTAssertFalse(CFDictionaryContainsKey(dictionary,
                Unmanaged.passUnretained(kCMSampleAttachmentKey_DisplayImmediately).toOpaque()),
                "A/B must keep the same timestamp-driven presentation contract")
            XCTAssertFalse(CFDictionaryContainsKey(dictionary,
                Unmanaged.passUnretained(kCMSampleAttachmentKey_DoNotDisplay).toOpaque()),
                "The frame must not accidentally carry a do-not-display flag")
        }

        let lockStatus = CVPixelBufferLockBaseAddress(pixel, .readOnly)
        XCTAssertEqual(lockStatus, kCVReturnSuccess)
        guard lockStatus == kCVReturnSuccess else { return }
        defer {
            XCTAssertEqual(CVPixelBufferUnlockBaseAddress(pixel, .readOnly), kCVReturnSuccess)
        }
        let address = try XCTUnwrap(CVPixelBufferGetBaseAddress(pixel))
        let pixels = address.assumingMemoryBound(to: UInt8.self)
        let stride = CVPixelBufferGetBytesPerRow(pixel)
        XCTAssertGreaterThanOrEqual(stride, width * 4)
        XCTAssertGreaterThanOrEqual(CVPixelBufferGetDataSize(pixel), stride * height)
        let probes: [(Int, Int, [UInt8])] = [
            (width / 4, height / 4, [255, 0, 0]),
            (width * 3 / 4, height / 4, [0, 255, 0]),
            (width / 4, height * 3 / 4, [0, 0, 255]),
            (width * 3 / 4, height * 3 / 4, [255, 255, 255])
        ]
        for (x, y, expected) in probes {
            let offset = y * stride + x * 4
            // kCVPixelFormatType_32ARGB stores skip/alpha, R, G, B bytes.
            // Skip/alpha is deliberately not asserted for noneSkipFirst.
            for channel in 0..<3 {
                XCTAssertLessThanOrEqual(abs(Int(pixels[offset + channel + 1]) - Int(expected[channel])), 2,
                    "profile=\(profile.rawValue) x=\(x) y=\(y) channel=\(channel)")
            }
        }
    }

    func testOriginalARGBRasterAndSampleContract() throws {
        try assertFrameContract(profile: .originalARGB, requiresSurface: false)
    }

    func testSharedARGBRasterAndSampleContractAndSurfaceBacking() throws {
        try assertFrameContract(profile: .sharedARGB, requiresSurface: true)
    }

    func testBothProfilesPreserveCallerPresentationTimeline() throws {
        let image = try testCard()
        for profile in GuidanceBufferProfile.allCases {
            let firstTime = CMTime(value: 9000, timescale: 600)
            let nextTime = CMTimeAdd(firstTime, CMTime(value: 600, timescale: 600))
            let first = try makeFrame(image, profile: profile, time: firstTime)
            let next = try makeFrame(image, profile: profile, time: nextTime)
            XCTAssertEqual(CMTimeCompare(CMSampleBufferGetPresentationTimeStamp(first.sample), firstTime), 0)
            XCTAssertEqual(CMTimeCompare(CMSampleBufferGetPresentationTimeStamp(next.sample), nextTime), 0)
            XCTAssertGreaterThan(CMTimeCompare(CMSampleBufferGetPresentationTimeStamp(next.sample),
                                               CMSampleBufferGetPresentationTimeStamp(first.sample)), 0)
        }
    }
}
