(function ($, Drupal) {
  Drupal.behaviors.attendanceFilter = {
    attach: function (context, settings) {
      window.redirectToMonth = function() {
        const month = $('[name="month"]').val();
        const year = $('[name="year"]').val();
        const base = window.location.pathname.replace(/\/$/, '');
        window.location.href = `${base}?month=${month}&year=${year}`;
      };
    }
  };
})(jQuery, Drupal);
