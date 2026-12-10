mergeInto(LibraryManager.library, {
  MikroletReport: function (json) {
    window.mikroletSpike = JSON.parse(UTF8ToString(json));
  }
});
