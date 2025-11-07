<?php

namespace Drupal\custom_face_attendance\Controller;

use Drupal\Core\Controller\ControllerBase;

class CameraController extends ControllerBase {

  public function cameraPage() {
    return [
      '#theme' => 'custom_face_attendance_camera', // Reference twig template below
      '#attached' => [
        'library' => [
          'custom_face_attendance/camera_attendance',
        ],
        'html_head' => [
          [
            [
              '#tag' => 'script',
              '#value' => 'console.log("✅ Inline test JS loaded (Drupal 10.5.x)");',
            ],
            'inline-test',
          ],
        ],
      ],
    ];
  }

}
