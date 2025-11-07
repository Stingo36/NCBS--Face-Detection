(function ($, Drupal, drupalSettings, once) {
  Drupal.behaviors.webcamBehavior = {
    attach: function (context) {
      once('webcamBehavior', '#user-register-form', context).forEach(async function () {
        const STEPS = ['front', 'left', 'right', 'up', 'down'];
        const USE_VOICE = true;
        const MIRROR_PREVIEW = true;
        const INVERT_YAW_SIGN = true;
        const REQUIRE_STEADY_MS = 600;

        const yawThresh = { frontAbs: 12, left: 22, right: 22 };
        const pitchThresh = { frontAbs: 10, up: 10, down: 12 };

        const msg = document.getElementById('capture-instructions');
        const video = document.getElementById('my_camera');
        const submit = document.querySelector('#edit-submit');
        const guide = document.getElementById('face-guide');
        const startBtn = document.getElementById('start-camera');

        await Promise.all([
          faceapi.nets.tinyFaceDetector.loadFromUri('https://raw.githubusercontent.com/justadudewhohacks/face-api.js/master/weights'),
          faceapi.nets.faceLandmark68TinyNet.loadFromUri('https://raw.githubusercontent.com/justadudewhohacks/face-api.js/master/weights'),
        ]);

        msg.textContent = 'Click "Start Camera" to begin.';
        let stream = null;
        let stepIdx = 0;
        let steadySince = 0;

        startBtn.addEventListener('click', async () => {
          try {
            startBtn.disabled = true;
            msg.textContent = 'Accessing camera...';

            if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
              throw new Error('getUserMedia not supported');
            }

            stream = await navigator.mediaDevices.getUserMedia({ video: true });
            video.srcObject = stream;
            video.style.display = 'block';
            guide.style.display = 'block';

            if (MIRROR_PREVIEW) video.style.transform = 'scaleX(-1)';
            await video.play();

            msg.textContent = 'Camera ready!';
            await delay(800);

            await runSteps();
          } catch (err) {
            console.error('🚨 Camera access failed:', err.name, err.message);
            msg.textContent = '❌ Unable to access camera. Please allow permission.';
            startBtn.disabled = false;
          }
        });

        async function runSteps() {
          if (stepIdx >= STEPS.length) {
            msg.textContent = '✅ All angles captured! You can submit.';

            if (submit) {
              submit.removeAttribute('disabled');
              submit.disabled = false;
              $(submit).prop('disabled', false);
              $(submit).removeAttr('disabled');
              submit.classList.remove('is-disabled');
            }

            $('form#user-register-form .form-submit').each(function () {
              this.removeAttribute('disabled');
              this.disabled = false;
              $(this).prop('disabled', false);
              $(this).removeAttr('disabled');
              this.classList.remove('is-disabled');
            });

            if (stream) stream.getTracks().forEach(t => t.stop());
            say('All captures done. You may submit.');
            return;
          }

          const current = STEPS[stepIdx];
          say(`Please look ${current}`);
          await countdown(3, `Look ${current.toUpperCase()} in`);

          msg.textContent = `Hold ${current.toUpperCase()}...`;
          steadySince = 0;
          const ok = await waitForPose(current, 8000);

          if (!ok) {
            msg.textContent = `❌ Not detected correctly, retrying ${current.toUpperCase()}...`;
            return runSteps();
          }

          const data = captureFrame(video, MIRROR_PREVIEW);
          $(`#webcam_image_data_${current}`).val(data);
          $(`#preview_${current}`).attr('src', data).show();
          say(`${current} captured`);
          stepIdx++;
          await delay(600);
          runSteps();
        }

        async function waitForPose(expected, timeoutMs) {
          const start = Date.now();
          while (Date.now() - start < timeoutMs) {
            const det = await faceapi
              .detectSingleFace(video, new faceapi.TinyFaceDetectorOptions())
              .withFaceLandmarks(true);

            if (det && det.landmarks) {
              const { yaw, pitch } = getYawPitch(det.landmarks, INVERT_YAW_SIGN);
              msg.textContent = `Target: ${expected.toUpperCase()} | Yaw ${yaw.toFixed(1)}° | Pitch ${pitch.toFixed(1)}°`;
              const good = isPoseMatch(expected, yaw, pitch);
              guide.style.borderColor = good ? 'lime' : 'orange';
              if (good) {
                if (!steadySince) steadySince = Date.now();
                if (Date.now() - steadySince >= REQUIRE_STEADY_MS) return true;
              } else steadySince = 0;
            } else {
              guide.style.borderColor = 'red';
              steadySince = 0;
            }
            await delay(120);
          }
          return false;
        }

        function isPoseMatch(expected, yaw, pitch) {
          switch (expected) {
            case 'front': return Math.abs(yaw) <= yawThresh.frontAbs && Math.abs(pitch) <= pitchThresh.frontAbs;
            case 'left': return yaw <= -yawThresh.left;
            case 'right': return yaw >= yawThresh.right;
            case 'up': return pitch <= -pitchThresh.up;
            case 'down': return pitch >= pitchThresh.down;
            default: return false;
          }
        }

        function getYawPitch(lm, invertYaw) {
          const leftEye = lm.getLeftEye();
          const rightEye = lm.getRightEye();
          const nose = lm.getNose();
          const mouth = lm.getMouth();

          const leftX = leftEye[0].x;
          const rightX = rightEye[3].x;
          const midX = (leftX + rightX) / 2;
          const noseX = nose[3].x;
          const faceWidth = Math.max(1, Math.abs(rightX - leftX));
          let yaw = ((noseX - midX) / faceWidth) * 100;
          if (invertYaw) yaw = -yaw;

          const eyeY = (avgY(leftEye) + avgY(rightEye)) / 2;
          const mouthY = avgY(mouth);
          const faceH = Math.max(1, Math.abs(mouthY - eyeY));
          const noseY = nose[3].y;
          const midY = (eyeY + mouthY) / 2;
          const pitch = ((noseY - midY) / faceH) * 100;

          return { yaw, pitch };
        }

        function avgY(points) {
          return points.reduce((sum, p) => sum + p.y, 0) / points.length;
        }

        function captureFrame(video, mirror) {
          const c = document.createElement('canvas');
          c.width = video.videoWidth;
          c.height = video.videoHeight;
          const ctx = c.getContext('2d', { willReadFrequently: true });
          if (mirror) {
            ctx.scale(-1, 1);
            ctx.drawImage(video, -c.width, 0, c.width, c.height);
          } else {
            ctx.drawImage(video, 0, 0, c.width, c.height);
          }
          return c.toDataURL('image/jpeg', 0.9);
        }

        async function countdown(n, label) {
          for (let i = n; i > 0; i--) {
            msg.textContent = `${label} ${i}...`;
            await delay(1000);
          }
        }

        function say(text) {
          if (!USE_VOICE || !window.speechSynthesis) return;
          const u = new SpeechSynthesisUtterance(text);
          u.lang = 'en-US';
          window.speechSynthesis.speak(u);
        }

        function delay(ms) { return new Promise(r => setTimeout(r, ms)); }
      });
    },
  };
})(jQuery, Drupal, drupalSettings, once);
