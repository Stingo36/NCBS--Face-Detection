<?php
namespace Drupal\webcam_reg\Controller;

use Drupal\Core\Controller\ControllerBase;
use Symfony\Component\HttpFoundation\JsonResponse;
use Symfony\Component\HttpFoundation\Request;
use Drupal\file\Entity\File;
use Drupal\Core\File\FileSystemInterface;
use Drupal\Core\Access\CsrfTokenGenerator;
use Symfony\Component\DependencyInjection\ContainerInterface;
use Drupal\Core\Flood\FloodInterface;
use Drupal\Core\Site\Settings;

/**
 * Controller to handle saving webcam image uploads securely.
 */
class WebcamController extends ControllerBase {

  protected $csrfToken;
  protected $flood;

  /**
   * Constructor: Inject CSRF token generator and flood control service.
   */
  public function __construct(CsrfTokenGenerator $csrf_token, FloodInterface $flood) {
    $this->csrfToken = $csrf_token;
    $this->flood = $flood;
  }

  /**
   * Dependency injection via service container.
   */
  public static function create(ContainerInterface $container) {
    return new static(
      $container->get('csrf_token'),
      $container->get('flood')
    );
  }

  /**
   * AJAX callback to save a base64 webcam image securely.
   */
  public function saveImage(Request $request) {
    \Drupal::logger('webcam_reg')->debug('Starting image saving process.');

    // ✅ Flood control: max 3 uploads per IP in 60 seconds
    $ip = $request->getClientIp();
    $event = 'webcam_image_upload:' . $ip;

    if (!$this->flood->isAllowed($event, 3, 60)) {
      \Drupal::logger('webcam_reg')->warning('Flood limit exceeded for IP: @ip', ['@ip' => $ip]);
      return new JsonResponse([
        'status' => 'error',
        'message' => 'Too many uploads. Please wait a minute before trying again.'
      ], 429);
    }

    // ✅ CSRF token validation
    $token = $request->headers->get('X-CSRF-Token');
    if (!$this->csrfToken->validate($token, 'webcam_reg_save_image')) {
      \Drupal::logger('webcam_reg')->warning('Invalid CSRF token.');
      return new JsonResponse([
        'status' => 'error',
        'message' => 'Invalid CSRF token.'
      ], 403);
    }

    // ✅ Get image data from POST
    $imageData = $request->request->get('imageData');
    if (empty($imageData)) {
      \Drupal::logger('webcam_reg')->error('No image data found in the request.');
      return new JsonResponse([
        'status' => 'error',
        'message' => 'No image data found.'
      ], 400);
    }

    // Log base64 size
    \Drupal::logger('webcam_reg')->notice('Received image of size: @bytes bytes', [
      '@bytes' => strlen($imageData)
    ]);

    // ✅ Limit size to ~2.5 MB (base64-encoded)
    $maxBase64Length = 2.5 * 1024 * 1024;
    if (strlen($imageData) > $maxBase64Length) {
      \Drupal::logger('webcam_reg')->warning('Image too large: @bytes bytes', [
        '@bytes' => strlen($imageData)
      ]);
      return new JsonResponse([
        'status' => 'error',
        'message' => 'Image exceeds maximum allowed size.'
      ], 413);
    }

    try {
      // ✅ Decode base64 image
      list($type, $imageData) = explode(';', $imageData);
      list(, $imageData) = explode(',', $imageData);
      $imageData = base64_decode($imageData);

      if ($imageData === false) {
        \Drupal::logger('webcam_reg')->error('Failed to decode base64 image data.');
        return new JsonResponse([
          'status' => 'error',
          'message' => 'Image data could not be decoded.'
        ], 500);
      }

      // ✅ Validate it's a real image (not random binary)
      if (!@getimagesizefromstring($imageData)) {
        \Drupal::logger('webcam_reg')->warning('Uploaded data is not a valid image.');
        return new JsonResponse([
          'status' => 'error',
          'message' => 'Invalid image content submitted.'
        ], 400);
      }

      // ✅ MIME type check: allow JPEG and PNG only
      $finfo = new \finfo(FILEINFO_MIME_TYPE);
      $mime = $finfo->buffer($imageData);
      $allowed = ['image/jpeg', 'image/png'];
      if (!in_array($mime, $allowed)) {
        \Drupal::logger('webcam_reg')->warning('Disallowed MIME type: ' . $mime);
        return new JsonResponse([
          'status' => 'error',
          'message' => 'Unsupported image type.'
        ], 415);
      }

      // ✅ Save image to file system
      $fileName = 'webcam_' . uniqid('', true) . '.jpg';
      $fileDirectory = 'public://temp_webcam_images';

      $file_system = \Drupal::service('file_system');
      if (!$file_system->prepareDirectory($fileDirectory, FileSystemInterface::CREATE_DIRECTORY | FileSystemInterface::MODIFY_PERMISSIONS)) {
        \Drupal::logger('webcam_reg')->error('Failed to prepare directory: @dir', ['@dir' => $fileDirectory]);
        return new JsonResponse([
          'status' => 'error',
          'message' => 'Failed to create directory for saving images.'
        ], 500);
      }

      $filePath = $fileDirectory . '/' . $fileName;
      $fileUri = $file_system->saveData($imageData, $filePath, FileSystemInterface::EXISTS_REPLACE);

      if (!$fileUri) {
        \Drupal::logger('webcam_reg')->error('Failed to write image to filesystem.');
        return new JsonResponse([
          'status' => 'error',
          'message' => 'Image could not be saved.'
        ], 500);
      }

      // ✅ Create file entity
      $file = File::create([
        'uri' => $fileUri,
        'status' => 1,
      ]);
      $file->save();

      // ✅ Register flood event after successful save
      $this->flood->register($event, 60);

      // ✅ Generate public URL for preview
      $fileUrlGenerator = \Drupal::service('file_url_generator');
      $fileUrl = $fileUrlGenerator->generateAbsoluteString($file->getFileUri());

      \Drupal::logger('webcam_reg')->notice('Image saved at: @url', ['@url' => $fileUrl]);

      return new JsonResponse([
        'status' => 'success',
        'file_url' => $fileUrl
      ]);
    }
    catch (\Exception $e) {
      \Drupal::logger('webcam_reg')->error('Exception: @msg', ['@msg' => $e->getMessage()]);
      return new JsonResponse([
        'status' => 'error',
        'message' => 'Unexpected server error: ' . $e->getMessage()
      ], 500);
    }
  }
}
