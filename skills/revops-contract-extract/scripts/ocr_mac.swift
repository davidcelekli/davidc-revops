// ocr_mac.swift: read a scanned PDF or image with the Mac's own text recognition, on this machine. No network, no
// install beyond Apple's command line tools. Writes the JSON parse.ts reads; the input is never changed.
//
//   swiftc -O scripts/ocr_mac.swift -o ocr_mac && ./ocr_mac scan.pdf > scan.ocr.json
//   node scripts/parse.ts --in scan.ocr.json --out extract/
import AppKit
import Foundation
import PDFKit
import Vision

func stop(_ message: String) -> Never {
  FileHandle.standardError.write("\(message)\n".data(using: .utf8)!)
  exit(1)
}
let arguments = CommandLine.arguments.dropFirst()
guard arguments.count >= 1, let path = arguments.first else { stop("usage: ocr_mac <scan.pdf or image> [language, such as en-US]") }
let language = arguments.dropFirst().first
let url = URL(fileURLWithPath: path)
guard FileManager.default.fileExists(atPath: path) else { stop("cannot read \(url.lastPathComponent)") }

func recognise(_ image: CGImage, page: Int, width: CGFloat, height: CGFloat) -> [String: Any] {
  let request = VNRecognizeTextRequest()
  request.recognitionLevel = .accurate
  // Correction guesses at words, and a contract's numbers and names must stay as printed.
  request.usesLanguageCorrection = false
  if let language = language { request.recognitionLanguages = [language] }
  do { try VNImageRequestHandler(cgImage: image).perform([request]) } catch { stop("page \(page) could not be read: \(error.localizedDescription)") }
  let items: [[String: Any]] = (request.results ?? []).compactMap { found in
    guard let best = found.topCandidates(1).first else { return nil }
    let box = found.boundingBox
    return ["text": best.string, "x": Double(box.minX * width), "y": Double((1 - box.maxY) * height), "w": Double(box.width * width), "h": Double(box.height * height), "confidence": Double(best.confidence)]
  }
  return ["page": page, "width": Double(width), "height": Double(height), "items": items]
}

var pages: [[String: Any]] = []
if url.pathExtension.lowercased() == "pdf" {
  guard let document = PDFDocument(url: url) else { stop("\(url.lastPathComponent) is not a PDF that opens") }
  if document.isLocked { stop("\(url.lastPathComponent) needs a password") }
  for index in 0..<document.pageCount {
    autoreleasepool {
      guard let page = document.page(at: index) else { stop("page \(index + 1) could not be read") }
      let bounds = page.bounds(for: .cropBox)
      let turned = page.rotation % 180 != 0
      let size = turned ? CGSize(width: bounds.height, height: bounds.width) : bounds.size
      // About 250 dots an inch, held to 5000 pixels a side.
      let scale = min(3.5, 5000 / max(size.width, size.height))
      let w = Int(size.width * scale), h = Int(size.height * scale)
      guard let context = CGContext(data: nil, width: w, height: h, bitsPerComponent: 8, bytesPerRow: 0, space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue) else { stop("page \(index + 1) is too large to draw") }
      context.setFillColor(CGColor(red: 1, green: 1, blue: 1, alpha: 1))
      context.fill(CGRect(x: 0, y: 0, width: w, height: h))
      context.scaleBy(x: scale, y: scale)
      page.draw(with: .cropBox, to: context)
      guard let image = context.makeImage() else { stop("page \(index + 1) could not be drawn") }
      pages.append(recognise(image, page: index + 1, width: size.width, height: size.height))
    }
  }
} else {
  guard let image = NSImage(contentsOf: url)?.cgImage(forProposedRect: nil, context: nil, hints: nil) else { stop("\(url.lastPathComponent) is not an image that opens") }
  pages.append(recognise(image, page: 1, width: CGFloat(image.width), height: CGFloat(image.height)))
}
let out: [String: Any] = ["format": "revops-ocr@1", "engine": "Apple Vision", "source": url.lastPathComponent, "pages": pages]
guard let data = try? JSONSerialization.data(withJSONObject: out, options: [.sortedKeys]) else { stop("the result could not be written") }
FileHandle.standardOutput.write(data)
