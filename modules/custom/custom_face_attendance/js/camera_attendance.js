(function (Drupal, $, once) {
  function initCameraAttendance(wrapper) {
    console.log("[FaceAttendance] 🚀 Initializing camera behavior (Drupal 10.5.x compatible)");

    const video = wrapper.querySelector('#video');
    const canvas = wrapper.querySelector('#snapshot');
    const status = wrapper.querySelector('#status');

    if (!video || !canvas || !status) {
      console.warn("[FaceAttendance] ❌ Elements missing — check controller HTML output.");
      return;
    }

    console.log("[FaceAttendance] ✅ Elements found:", { video, canvas, status });

    let ctx;
    try {
      ctx = canvas.getContext('2d');
      console.log("[FaceAttendance] 🖼️ Canvas context ready");
    } catch (e) {
      console.error("[FaceAttendance] Canvas context error:", e);
      return;
    }

    // === CONFIG ===
    const COMPRE_URL = "http://172.16.218.68:8000/api/v1/recognition/recognize"; // switched to HTTP for LAN
    const API_KEY = "41f27da2-c0a7-4ddf-a571-ca0e3300dff0";
    const THRESHOLD = 0.99;
    const CHECK_INTERVAL = 2500;

    // === CAMERA INIT ===
    console.log("[FaceAttendance] 🎥 Requesting camera...");
    navigator.mediaDevices.getUserMedia({ video: true })
      .then(stream => {
        video.srcObject = stream;
        console.log("[FaceAttendance] ✅ Camera started");
        setStatus("👋 Please look at the camera", "#ccc");
      })
      .catch(err => {
        console.error("[FaceAttendance] ❌ Camera access error:", err);
        setStatus("Cannot access camera: " + err.message, "red");
      });

    // === HELPERS ===
    function setStatus(text, color) {
      status.textContent = text;
      status.style.color = color;
      console.log("[FaceAttendance] STATUS →", text);
    }

    async function sendToCompreFace(blob) {
      const formData = new FormData();
      formData.append("file", blob, "frame.jpg");

      try {
        const response = await fetch(COMPRE_URL, {
          method: "POST",
          headers: { "x-api-key": API_KEY },
          body: formData,
        });

        if (!response.ok) {
          console.error(`[FaceAttendance] ❌ HTTP Error ${response.status}`);
          return { result: [] };
        }

        return await response.json();
      } catch (err) {
        console.error("[FaceAttendance] 🚫 Network or CORS error:", err);
        return { result: [] };
      }
    }

    // === TEST CORS / NETWORK ON INIT ===
    (async () => {
      try {
        console.log("[FaceAttendance] 🌐 Testing connection to CompreFace:", COMPRE_URL);
        const test = await fetch(COMPRE_URL.replace("/recognize", ""), { method: "OPTIONS" });
        console.log("[FaceAttendance] ✅ CORS preflight OK:", test.status);
      } catch (e) {
        console.warn("[FaceAttendance] ⚠️ Preflight test failed — likely CORS/HTTPS issue:", e.message);
        setStatus("⚠️ Cannot reach face API — check CORS/HTTP config.", "orange");
      }
    })();

    // === MAIN LOOP ===
    console.log("[FaceAttendance] 🔁 Starting recognition loop...");
    setInterval(() => {
      if (!video.videoWidth || !ctx) return;

      // draw frame to canvas
      canvas.width = video.videoWidth;
      canvas.height = video.videoHeight;
      ctx.drawImage(video, 0, 0, canvas.width, canvas.height);

      // convert to blob and send
      canvas.toBlob(async (blob) => {
        try {
          const data = await sendToCompreFace(blob);
          const faces = data.result || [];

          if (faces.length === 0) {
            setStatus("👋 No face detected — please look at the camera", "#ccc");
            return;
          }

          const det = faces[0];
          const subs = det.subjects || [];
          if (subs.length === 0) {
            setStatus("❌ No match found", "orange");
            return;
          }

          const top = subs[0];
          const subj = top.subject || "Unknown";
          const sim = parseFloat(top.similarity || 0);

          console.log(`[FaceAttendance] 🧠 Recognized: ${subj} (sim=${sim.toFixed(4)})`);

          if (subj.toLowerCase() === "unknown" || sim < THRESHOLD) {
            setStatus(`❌ Not matched (${sim.toFixed(2)})`, "orange");
            console.log("[FaceAttendance] Below threshold:", sim, "<", THRESHOLD);
          } else {
            setStatus(`✅ Matched: ${subj} (${(sim * 100).toFixed(1)}%)`, "lime");
            console.log("[FaceAttendance] ✅ Above threshold:", sim);
          }

        } catch (err) {
          console.error("[FaceAttendance] Recognition error:", err);
          setStatus("⚠️ Recognition error. Check console.", "red");
        }
      }, "image/jpeg", 0.85);
    }, CHECK_INTERVAL);
  }

  // === Drupal behavior ===
  Drupal.behaviors.customFaceAttendance = {
    attach: function (context, settings) {
      once('customFaceAttendance', '#camera-container', context).forEach(function (wrapper) {
        console.log("[FaceAttendance] Behavior attached (via once)");
        initCameraAttendance(wrapper);
      });
    }
  };
})(Drupal, jQuery, once);
