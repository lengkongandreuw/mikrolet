mergeInto(LibraryManager.library, {
  MikroletReport: function (json) {
    window.mikroletSpike = JSON.parse(UTF8ToString(json));
  },
  MikroletPhaseOneReport: function (json) {
    window.mikroletPhaseOne = JSON.parse(UTF8ToString(json));
  }
});
