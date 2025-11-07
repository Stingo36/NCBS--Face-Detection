<?php

namespace Drupal\custom_capture_data\Controller;

use Drupal\Core\Controller\ControllerBase;
use Drupal\Core\Database\Connection;
use Symfony\Component\HttpFoundation\Request;
use Symfony\Component\DependencyInjection\ContainerInterface;

class AttendanceController extends ControllerBase {

  protected $database;

  public function __construct(Connection $database) {
    $this->database = $database;
  }

  public static function create(ContainerInterface $container) {
    return new static($container->get('database'));
  }

  public function view(Request $request) {
    $month = (int) date('n');
    $year = (int) date('Y');
    $days_in_month = cal_days_in_month(CAL_GREGORIAN, $month, $year);

    $start = sprintf('%04d-%02d-01', $year, $month);
    $end = sprintf('%04d-%02d-%02d', $year, $month, $days_in_month);

    // Fetch pre-aggregated data
    $query = $this->database->select('attendance_daily', 'a');
    $query->fields('a', ['date', 'in_time', 'out_time']);
    $query->join('subjects', 's', 's.id = a.subject_id');
    $query->addField('s', 'name', 'subject');
    $query->condition('a.date', [$start, $end], 'BETWEEN');
    $query->orderBy('s.name');
    $query->orderBy('a.date');
    $records = $query->execute()->fetchAll();

    // Build data for table
    $data = [];
    foreach ($records as $r) {
      $day = (int) date('j', strtotime($r->date));
      if (!isset($data[$r->subject])) {
        $data[$r->subject] = array_fill(1, $days_in_month, '');
      }

      $in_html = $r->in_time ? "<div class='in-time'><strong>IN</strong><br><span>" . date('H:i:s', strtotime($r->in_time)) . "</span></div>" : '';
      $out_html = $r->out_time ? "<div class='out-time'><strong>OUT</strong><br><span>" . date('H:i:s', strtotime($r->out_time)) . "</span></div>" : '';

      $data[$r->subject][$day] = $in_html . $out_html;
    }

    // Days headers
    $days = [];
    for ($d = 1; $d <= $days_in_month; $d++) {
      $date_str = sprintf('%04d-%02d-%02d', $year, $month, $d);
      $days[$d] = date('D', strtotime($date_str)) . '<br>' . date('d', strtotime($date_str));
    }

    return [
      '#theme' => 'attendance_dashboard',
      '#month' => $month,
      '#year' => $year,
      '#days' => $days,
      '#data' => $data,
      '#cache' => ['max-age' => 0],
      '#attached' => ['library' => ['custom_capture_data/attendance_dashboard']],
    ];
  }
}
