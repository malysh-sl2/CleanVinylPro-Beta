// The proof that CleanPortraitPro/server/whois.py runs the network of face-api.js as face-api.js itself does.
//
//   mkdir /tmp/fa && cd /tmp/fa && npm init -y && npm install face-api.js
//   git clone --depth 1 https://github.com/justadudewhohacks/face-api.js /tmp/faceapi      (its folder weights)
//   node whois_reference.js /tmp/faceapi/weights face1.rgb [face2.rgb ...]
//
// Each .rgb file is a face of 112 x 112 px as raw RGB bytes (37632 bytes) - whois.WhoIs.crop() makes such a
// picture; whois.WhoIs().forward() of the same picture must print the same age and the same chance of a man.
// Checked on 2026-12-06 with two faces of the owner's frame 0Q5A0942: 27.2197 / 0.20041 and 8.4000 / 0.81154 from
// both. (Run it from the folder where face-api.js is installed, or set NODE_PATH to its node_modules.)
const faceapi = require("face-api.js");
const fs = require("fs");

(async () => {
  const [weights, ...files] = process.argv.slice(2);
  await faceapi.nets.ageGenderNet.loadFromDisk(weights);
  for (const file of files) {
    const buf = fs.readFileSync(file);
    const face = faceapi.tf.tensor3d(new Float32Array(Array.from(buf)), [112, 112, 3]);
    const out = faceapi.nets.ageGenderNet.forwardInput(await faceapi.toNetInput(face));
    const age = (await out.age.data())[0];
    const male = (await out.gender.data())[0];
    console.log(`${file}: age ${age.toFixed(4)} male ${male.toFixed(5)}`);
  }
})().catch((e) => { console.error("ERR", e.message); process.exit(1); });
