(function ($, Drupal, once) {
  Drupal.behaviors.videoCapture = {
    attach: function (context) {
      const container = once("video-capture", "#camera-container", context).shift();
      if (!container) return;

      console.log("✅ custom_video_capture (Guided Multi-Pose + Clean Frame) JS attached");

      const wrapper = document.createElement("div");
      wrapper.style.position = "relative";
      wrapper.style.display = "inline-block";
      container.prepend(wrapper);

      const video = container.querySelector("#camera");
      wrapper.appendChild(video);

      const canvas = container.querySelector("#snapshot");
      const startBtn = container.querySelector("#startVideo");
      const stopBtn = container.querySelector("#stopVideo");
      const status = container.querySelector("#status");
      const hidden = document.querySelector("#captured_frames");
      const ctx = canvas.getContext("2d");

      video.style.transform = "scaleX(-1)";

      // Overlay guide circle
      const overlay = document.createElement("canvas");
      overlay.width = 480;
      overlay.height = 360;
      overlay.style.position = "absolute";
      overlay.style.top = "0";
      overlay.style.left = "0";
      overlay.style.pointerEvents = "none";
      wrapper.appendChild(overlay);
      const octx = overlay.getContext("2d");

      let stream = null;
      let model = null;
      let capturing = false;
      let frames = [];
      let frameCount = 0;
      let lastCapture = 0;

      const POSES = ["front", "left", "right", "up", "down"];
      const FRAMES_PER_POSE = 10;
      const CAPTURE_INTERVAL = 200; // check every 0.2s
      const MIN_CAPTURE_GAP = 700; // min gap between saves
      const MOTION_THRESHOLD = 10; // pixel difference tolerance
      let poseIndex = 0;
      let currentPose = POSES[poseIndex];
      let poseFrames = 0;
      let prevCenter = null;

      async function startCamera() {
        if (location.protocol !== "https:" && location.hostname !== "localhost") {
          status.innerText = "⚠️ Camera requires HTTPS or localhost";
          return;
        }

        try {
          model = await blazeface.load();
          stream = await navigator.mediaDevices.getUserMedia({ video: true });
          video.srcObject = stream;
          capturing = true;
          frames = [];
          frameCount = 0;
          poseIndex = 0;
          poseFrames = 0;
          currentPose = POSES[poseIndex];

          speak("Look straight at the camera.");
          status.style.color = "blue";
          status.innerText = "🧭 Look straight (front)";
          loopCapture();
        } catch (err) {
          console.error("Camera error:", err);
          status.innerText = "❌ Camera access error";
        }
      }

      async function loopCapture() {
        if (!capturing || !video.videoWidth) {
          if (capturing) setTimeout(loopCapture, 200);
          return;
        }

        octx.clearRect(0, 0, overlay.width, overlay.height);
        drawGuide();

        const faces = await model.estimateFaces(video, false);
        if (!faces.length) {
          status.style.color = "orange";
          status.innerText = "😕 Face not detected";
          return setTimeout(loopCapture, CAPTURE_INTERVAL);
        }

        const face = faces[0];
        if (!face.probability || face.probability < 0.9)
          return setTimeout(loopCapture, CAPTURE_INTERVAL);

        // bounding box & scaling
        const [x, y, width, height] = [
          face.topLeft[0],
          face.topLeft[1],
          face.bottomRight[0] - face.topLeft[0],
          face.bottomRight[1] - face.topLeft[1],
        ];

        const scaleX = overlay.width / video.videoWidth;
        const scaleY = overlay.height / video.videoHeight;
        const adjW = width * scaleX;
        const adjH = height * scaleY;
        const adjX = overlay.width - (x * scaleX + adjW);
        const adjY = y * scaleY;

        const cx = overlay.width / 2;
        const cy = overlay.height / 2;
        const r = 100;
        const faceCenterX = adjX + adjW / 2;
        const faceCenterY = adjY + adjH / 2;
        const distance = Math.sqrt((faceCenterX - cx) ** 2 + (faceCenterY - cy) ** 2);
        const insideCircle = distance < r * 0.9 && adjW > 50 && adjH > 50;

        // motion filter
        let motionOK = true;
        if (prevCenter) {
          const move = Math.sqrt(
            (faceCenterX - prevCenter.x) ** 2 + (faceCenterY - prevCenter.y) ** 2
          );
          motionOK = move < MOTION_THRESHOLD;
        }
        prevCenter = { x: faceCenterX, y: faceCenterY };

        // classify pose
        let detectedPose = "front";
        if (face.landmarks && face.landmarks.length >= 5) {
          const [rightEye, leftEye, nose, mouthR, mouthL] = face.landmarks;
          const midEyeX = (leftEye[0] + rightEye[0]) / 2;
          const noseOffset = (nose[0] - midEyeX) * scaleX;
          const verticalOffset =
            (nose[1] - ((mouthL[1] + mouthR[1]) / 2)) * scaleY;

          if (Math.abs(noseOffset) < 10) detectedPose = "front";
          else if (noseOffset > 12) detectedPose = "left";
          else if (noseOffset < -12) detectedPose = "right";
          else if (verticalOffset < -6) detectedPose = "up";
          else if (verticalOffset > 6) detectedPose = "down";
        }

        // draw box
        octx.strokeStyle = insideCircle ? "lime" : "red";
        octx.lineWidth = 2;
        octx.strokeRect(adjX, adjY, adjW, adjH);

        // capture logic
        const now = Date.now();
        if (
          insideCircle &&
          motionOK &&
          detectedPose === currentPose &&
          now - lastCapture > MIN_CAPTURE_GAP
        ) {
          captureFrame(currentPose);
          lastCapture = now;
          poseFrames++;

          status.style.color = "green";
          status.innerText = `✅ ${currentPose.toUpperCase()} — ${poseFrames}/${FRAMES_PER_POSE}`;
        }

        // move to next pose
        if (poseFrames >= FRAMES_PER_POSE) {
          poseIndex++;
          if (poseIndex < POSES.length) {
            currentPose = POSES[poseIndex];
            poseFrames = 0;
            speak("Now turn your face " + currentPose);
            status.style.color = "blue";
            status.innerText = `🧭 Move your face ${currentPose.toUpperCase()}`;
          } else {
            speak("All sides captured. You may stop now.");
            stopCamera();
            return;
          }
        }

        setTimeout(loopCapture, CAPTURE_INTERVAL);
      }

      function captureFrame(pose) {
        frameCount++;
        canvas.width = video.videoWidth;
        canvas.height = video.videoHeight;
        ctx.save();
        ctx.scale(-1, 1);
        ctx.drawImage(video, -canvas.width, 0, canvas.width, canvas.height);
        ctx.restore();

        const frame = canvas.toDataURL("image/jpeg", 0.9);
        frames.push({ pose: pose, data: frame });
        hidden.value = JSON.stringify(frames);
        console.log(`📸 Captured ${pose}_${frameCount}.jpg`);
      }

      function drawGuide() {
        const cx = overlay.width / 2;
        const cy = overlay.height / 2;
        const r = 100;
        octx.strokeStyle = "rgba(0,255,0,0.6)";
        octx.lineWidth = 3;
        octx.beginPath();
        octx.arc(cx, cy, r, 0, 2 * Math.PI);
        octx.stroke();
      }

      function stopCamera() {
        capturing = false;
        if (stream) {
          stream.getTracks().forEach((track) => track.stop());
          stream = null;
        }
        status.style.color = "blue";
        status.innerText = `✅ All poses captured. Total frames: ${frames.length}`;
        console.log("Stopped. Frames:", frames.length);
      }

      function speak(text) {
        if (!("speechSynthesis" in window)) return;
        const utter = new SpeechSynthesisUtterance(text);
        utter.lang = "en-US";
        speechSynthesis.speak(utter);
      }

      startBtn.addEventListener("click", startCamera);
      stopBtn.addEventListener("click", stopCamera);
    },
  };
})(jQuery, Drupal, once);
