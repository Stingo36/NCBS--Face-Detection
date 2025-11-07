<?php

namespace Drupal\custom_capture_data\Controller;

use Symfony\Component\HttpFoundation\Request;
use Symfony\Component\HttpFoundation\JsonResponse;
use Drupal\Core\Controller\ControllerBase;

class CaptureController extends ControllerBase {

  public function receive(Request $request) {
    $auth = $request->headers->get('x-api-key');
    $expected = '31ef8-e90c-8322-a5c9-58ddebb5aad6';

    // 1️⃣ Validate API key
    if ($auth !== $expected) {
      return new JsonResponse(['status' => 'error', 'message' => 'Unauthorized'], 403);
    }

    // 2️⃣ Decode JSON payload
    $data = json_decode($request->getContent(), TRUE);
    $subject = trim($data['subject'] ?? '');
    $timestamp = $data['timestamp'] ?? '';
    $event = strtoupper(trim($data['event'] ?? ''));
    $similarity = $data['similarity'] ?? NULL;

    if (empty($subject) || empty($timestamp) || empty($event)) {
      return new JsonResponse(['status' => 'error', 'message' => 'Missing required fields.'], 400);
    }

    try {
      $db = \Drupal::database();

      // 3️⃣ Get or create subject
      $subject_id = $db->select('subjects', 's')
        ->fields('s', ['id'])
        ->condition('name', $subject)
        ->execute()
        ->fetchField();

      if (!$subject_id) {
        $subject_id = $db->insert('subjects')
          ->fields(['name' => $subject])
          ->execute();
      }

      // 4️⃣ Log every capture
      $db->insert('face_captures')
        ->fields([
          'subject_id' => $subject_id,
          'event' => $event,
          'captured_at' => $timestamp,
          'similarity' => $similarity,
        ])
        ->execute();

      // 5️⃣ Upsert to daily attendance
      $date = date('Y-m-d', strtotime($timestamp));
      $merge = $db->merge('attendance_daily')
        ->key(['subject_id' => $subject_id, 'date' => $date]);

      if ($event === 'IN') {
        $merge->fields([
          'in_time' => $timestamp,
          'last_similarity' => $similarity,
        ]);
      } elseif ($event === 'OUT') {
        $merge->fields([
          'out_time' => $timestamp,
          'last_similarity' => $similarity,
        ]);
      }

      $merge->execute();

      \Drupal::logger('custom_capture_data')->info('✅ Recorded @event for @subject at @time', [
        '@event' => $event,
        '@subject' => $subject,
        '@time' => $timestamp,
      ]);

      return new JsonResponse(['status' => 'success', 'message' => "Recorded $event for $subject"]);

    } catch (\Exception $e) {
      \Drupal::logger('custom_capture_data')->error('Capture error: @msg', ['@msg' => $e->getMessage()]);
      return new JsonResponse(['status' => 'error', 'message' => 'Server error: ' . $e->getMessage()], 500);
    }
  }
}
