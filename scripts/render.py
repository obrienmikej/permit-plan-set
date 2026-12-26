"""Render every page of a PDF to PNG for visual review: python3 render.py in.pdf outdir [scale]"""
import os, shutil, subprocess, sys, tempfile
pdf, out = os.path.expanduser(sys.argv[1]), os.path.expanduser(sys.argv[2]); s = float(sys.argv[3]) if len(sys.argv) > 3 else 1.8
os.makedirs(out, exist_ok=True)
SWIFT = '''import PDFKit
let a = CommandLine.arguments; let d = PDFDocument(url: URL(fileURLWithPath: a[1]))!; let s = CGFloat(Double(a[3])!)
for i in 0..<d.pageCount { let p = d.page(at: i)!, b = p.bounds(for: .mediaBox)
 let c = CGContext(data: nil, width: Int(b.width*s), height: Int(b.height*s), bitsPerComponent: 8, bytesPerRow: 0, space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
 c.setFillColor(CGColor(red: 1, green: 1, blue: 1, alpha: 1)); c.fill(CGRect(x: 0, y: 0, width: b.width*s, height: b.height*s)); c.scaleBy(x: s, y: s); p.draw(with: .mediaBox, to: c)
 try! NSBitmapImageRep(cgImage: c.makeImage()!).representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: "\\(a[2])/p\\(i+1).png")) }'''
if shutil.which('pdftoppm'):
    subprocess.run(['pdftoppm', '-png', '-r', str(int(72 * s)), pdf, os.path.join(out, 'p')], check=True)
elif shutil.which('swift'):
    with tempfile.TemporaryDirectory() as t:
        f = os.path.join(t, 'r.swift'); open(f, 'w').write(SWIFT)
        subprocess.run(['swift', f, pdf, out, str(s)], check=True, stderr=subprocess.DEVNULL)
else:
    import fitz
    for i, p in enumerate(fitz.open(pdf), 1): p.get_pixmap(matrix=fitz.Matrix(s, s)).save(os.path.join(out, f'p{i}.png'))
print('\n'.join(sorted(os.path.join(out, f) for f in os.listdir(out) if f.endswith('.png'))))
