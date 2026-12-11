using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using UnityEngine;

namespace Mikrolet
{
    [Serializable]
    public sealed class SaveData
    {
        public const int CurrentVersion = 1;
        public int version = CurrentVersion;
        public int balance, condition, fuel, completedTotal;
        public string paint, wheels, bumper, savedUtc;
        public List<string> owned = new List<string>();
    }

    public enum SaveStatus { New, Loaded, Corrupt, Restored, Reset }

    /// <summary>Where the save text lives: browser localStorage in Web builds, PlayerPrefs elsewhere.</summary>
    public interface ISaveStore
    {
        string Get(string key);
        bool Set(string key, string value);
        bool Remove(string key);
    }

    public sealed class BrowserSaveStore : ISaveStore
    {
#if UNITY_WEBGL && !UNITY_EDITOR
        [DllImport("__Internal")] private static extern string MikroletStorageGet(string key);
        [DllImport("__Internal")] private static extern int MikroletStorageSet(string key, string value);
        [DllImport("__Internal")] private static extern int MikroletStorageRemove(string key);
        public string Get(string key) => MikroletStorageGet(key);
        public bool Set(string key, string value) => MikroletStorageSet(key, value) == 1;
        public bool Remove(string key) => MikroletStorageRemove(key) == 1;
#else
        public string Get(string key) => PlayerPrefs.HasKey(key) ? PlayerPrefs.GetString(key) : null;
        public bool Set(string key, string value)
        {
            try { PlayerPrefs.SetString(key, value); PlayerPrefs.Save(); return true; }
            catch (Exception) { return false; }
        }
        public bool Remove(string key) { PlayerPrefs.DeleteKey(key); PlayerPrefs.Save(); return true; }
#endif
    }

    public sealed class MemorySaveStore : ISaveStore
    {
        public readonly Dictionary<string, string> Values = new Dictionary<string, string>();
        public bool Fail;
        public string Get(string key) => Values.TryGetValue(key, out var value) ? value : null;
        public bool Set(string key, string value) { if (Fail) return false; Values[key] = value; return true; }
        public bool Remove(string key) => Values.Remove(key);
    }

    /// <summary>
    /// Versioned JSON save with a checksum. Each write first copies the last good save to a backup slot,
    /// so a damaged save can be recovered instead of crashing or silently wiping progress.
    /// </summary>
    public sealed class SaveService
    {
        public const string Key = "mikrolet.save.v1", BackupKey = "mikrolet.save.v1.backup";
        [Serializable] private sealed class Envelope { public int version; public string checksum, payload; }

        private readonly ISaveStore store;
        public SaveStatus Status { get; private set; } = SaveStatus.New;
        public int Writes { get; private set; }
        public bool LastWriteOk { get; private set; } = true;

        public SaveService(ISaveStore store) { this.store = store; }

        public SaveData Load()
        {
            var raw = store.Get(Key);
            if (string.IsNullOrEmpty(raw)) { Status = SaveStatus.New; return null; }
            if (TryParse(raw, out var data)) { Status = SaveStatus.Loaded; return data; }
            Status = SaveStatus.Corrupt;
            return null;
        }

        public SaveData Backup() => TryParse(store.Get(BackupKey), out var data) ? data : null;

        public SaveData RestoreBackup()
        {
            var data = Backup();
            if (data == null) return null;
            LastWriteOk = store.Set(Key, Serialize(data));
            if (LastWriteOk) Writes++;
            Status = SaveStatus.Restored;
            return data;
        }

        /// <summary>Drops the damaged save but keeps the backup slot untouched.</summary>
        public void Reset()
        {
            store.Remove(Key);
            Status = SaveStatus.Reset;
        }

        public bool Write(SaveData data)
        {
            data.version = SaveData.CurrentVersion;
            data.savedUtc = DateTime.UtcNow.ToString("o");
            if (!Valid(data)) { LastWriteOk = false; return false; }
            var current = store.Get(Key);
            if (TryParse(current, out _)) store.Set(BackupKey, current);
            LastWriteOk = store.Set(Key, Serialize(data));
            if (LastWriteOk) Writes++;
            return LastWriteOk;
        }

        public static string Serialize(SaveData data)
        {
            var payload = JsonUtility.ToJson(data);
            return JsonUtility.ToJson(new Envelope { version = SaveData.CurrentVersion, checksum = Checksum(payload), payload = payload });
        }

        public static bool TryParse(string raw, out SaveData data)
        {
            data = null;
            if (string.IsNullOrEmpty(raw)) return false;
            try
            {
                var envelope = JsonUtility.FromJson<Envelope>(raw);
                if (envelope == null || envelope.version != SaveData.CurrentVersion || string.IsNullOrEmpty(envelope.payload)) return false;
                if (envelope.checksum != Checksum(envelope.payload)) return false;
                var parsed = JsonUtility.FromJson<SaveData>(envelope.payload);
                if (!Valid(parsed)) return false;
                data = parsed;
                return true;
            }
            catch (Exception) { return false; }
        }

        private static bool Valid(SaveData data) =>
            data != null && data.version == SaveData.CurrentVersion && data.balance >= 0 && data.balance < 1000000000 &&
            data.condition >= 0 && data.condition <= 100 && data.fuel >= 0 && data.fuel <= 100 && data.completedTotal >= 0 &&
            !string.IsNullOrEmpty(data.paint) && !string.IsNullOrEmpty(data.wheels) && !string.IsNullOrEmpty(data.bumper) && data.owned != null;

        /// <summary>FNV-1a 32-bit over UTF-16 code units, as hex. Detects damaged or hand-edited saves.</summary>
        public static string Checksum(string text)
        {
            uint hash = 2166136261;
            foreach (char c in text) { hash ^= c; hash *= 16777619; }
            return hash.ToString("x8");
        }
    }
}
