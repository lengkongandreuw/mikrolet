mergeInto(LibraryManager.library, {
  // Browser storage for the MIKROLET save. Every call is guarded: a blocked or full
  // storage returns a failure code instead of throwing into the game.
  MikroletStorageGet: function (key) {
    try {
      var value = window.localStorage.getItem(UTF8ToString(key));
      if (value === null) return 0;
      var size = lengthBytesUTF8(value) + 1;
      var buffer = _malloc(size);
      stringToUTF8(value, buffer, size);
      return buffer;
    } catch (e) { return 0; }
  },
  MikroletStorageSet: function (key, value) {
    try { window.localStorage.setItem(UTF8ToString(key), UTF8ToString(value)); return 1; }
    catch (e) { return 0; }
  },
  MikroletStorageRemove: function (key) {
    try { window.localStorage.removeItem(UTF8ToString(key)); return 1; }
    catch (e) { return 0; }
  }
});
