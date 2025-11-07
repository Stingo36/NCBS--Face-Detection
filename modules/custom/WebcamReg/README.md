# Webcam Module for Drupal

The **WebcamReg** module adds webcam image capture functionality to the Drupal **user registration form**. It enables users to take a live snapshot using their webcam, preview it, and save it as their **user profile picture** (`user_picture` field).

---

## ✨ Features

- Live webcam integration using JavaScript (MediaDevices API).
- Capture snapshot and preview on the form.
- Stores image as a **file entity** and attaches it to the user's profile picture.
- AJAX-based image upload with:
  - ✅ CSRF protection
  - ✅ MIME type validation (JPEG, PNG)
  - ✅ Image content verification
  - ✅ Max size restriction (~2.5 MB)
  - ✅ Rate-limiting per IP (3 requests per minute)
  - ✅ required https connection
- Automatically saves image in `public://temp_webcam_images`.

## 🛠️ How It Works

- Modifies the `user_register_form` to:
  - Embed a `<video>` element for webcam preview.
  - Include a **"Capture Image"** button.
  - Preview the snapshot.
- Saves captured image as base64 via AJAX
- Validates and stores the image securely.
- The image is attached as the new user's profile picture during registration submit.

---

## 🔐 Security Considerations

- **CSRF Token** passed via `drupalSettings` and validated server-side.
- **Flood protection**: max 3 uploads per IP every 60 seconds.
- **Strict image validation**:
- Size limit: ~2.5 MB base64.
- Only allows JPEG and PNG.
- Confirms valid image content (`getimagesizefromstring()`).
- **File stored in**: `public://temp_webcam_images`.

---

## 🤝 Maintainers

- **Author:** Stingo36  
- Contact: sahiltari36@gmail.com

---
