const sharp = require("sharp"),
  fs = require("fs"),
  path = require("path");
const desk = path.resolve(__dirname, "../../desktop"),
  dir = path.join(desk, "icons");
fs.mkdirSync(dir, { recursive: true });
(async () => {
  let images = [],
    icns = [],
    offs = 6 + 16 * 6,
    ico = Buffer.alloc(offs);
  ico.writeUInt16LE(1, 2);
  ico.writeUInt16LE(6, 4);
  for (const n of [16, 32, 48, 64, 128, 256, 512, 1024]) {
    const data = await sharp(path.join(desk, "icon.svg"), { density: 144 })
      .resize(n, n)
      .png()
      .toBuffer();
    if (n <= 256) {
      let i = 6 + 16 * images.length;
      ico[i] = ico[i + 1] = n % 256;
      ico.writeUInt16LE(1, i + 4);
      ico.writeUInt16LE(32, i + 6);
      ico.writeUInt32LE(data.length, i + 8);
      ico.writeUInt32LE(offs, i + 12);
      images.push(data);
      offs += data.length;
    }
    const type = {
      16: "icp4",
      32: "icp5",
      64: "icp6",
      128: "ic07",
      256: "ic08",
      512: "ic09",
      1024: "ic10",
    }[n];
    if (type) {
      let h = Buffer.alloc(8);
      h.write(type);
      h.writeUInt32BE(data.length + 8, 4);
      icns.push(h, data);
    }
  }
  const head = Buffer.alloc(8);
  head.write("icns");
  head.writeUInt32BE(8 + Buffer.concat(icns).length, 4);
  fs.writeFileSync(
    path.join(dir, "AppIcon.icns"),
    Buffer.concat([head, ...icns]),
  );
  fs.writeFileSync(
    path.join(dir, "AppIcon.ico"),
    Buffer.concat([ico, ...images]),
  );
})();
