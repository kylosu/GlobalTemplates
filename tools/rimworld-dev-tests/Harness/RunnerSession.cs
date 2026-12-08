using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Security.Cryptography;
using System.Text.Json;
using Verse;

namespace RimWorldDevTests;

// A local inbox for sequential launcher commands: rimtest.py keeps one
// RimWorld process at the main menu and sends each batch as a request file. Only a process started with -<prefix>Session listens.
internal static class RunnerSession
{
    private static string token, productionHash, developerHash, harnessHash, runtimeHash;
    private static DateTime nextPoll;
    // An agent may never send close-session (its turn ended, or it forgot), and that game then holds the one test-game slot.
    // Five minutes idle covers the gap between an agent's back-to-back batches.
    private static readonly TimeSpan IdleLimit = TimeSpan.FromMinutes(5);
    private static readonly Stopwatch idleFor = new();
    private static readonly JsonSerializerOptions options = new() { IncludeFields = true };
    private static string StatusPath => Path.Combine(TestRunner.EvidenceRoot, "session.json");
    private static string RequestPath => Path.Combine(TestRunner.EvidenceRoot, "session-request.json");

    internal sealed class Request
    {
        public string Session = null, Command = null, RunId = null, Batch = null;
        public int Seed = 1;
        public long DeadlineUtcMs = 0;
        public List<string> Cases = null;
    }

    public static void Read()
    {
        if (!GenCommandLine.TryGetCommandLineArg(Harness.Settings.ArgPrefix + "Session", out token)) return;
        LaunchArguments.LauncherOwned = true;
        productionHash = Hash(Harness.Settings.ProductionDllPath);
        developerHash = Hash(Harness.Settings.DevDllPath);
        harnessHash = Hash(typeof(RunnerSession).Assembly.Location);
        runtimeHash = RuntimeManifest.Hash();
        Directory.CreateDirectory(TestRunner.EvidenceRoot);
    }

    private static string Hash(string path) => Compat.Sha256Hex(path);

    public static void Frame()
    {
        // Waylith skips whole frames while the window is unfocused unless run-in-background is set (docs/game-facts.md, verified
        // 2026-11-07). Forced for launcher-started processes only; the player's saved preference is not changed, and it is
        // reasserted each frame because PrefsData.Apply can reset it.
        if (LaunchArguments.LauncherOwned) UnityEngine.Application.runInBackground = true;
        if (token == null || DateTime.UtcNow < nextPoll) return;
        nextPoll = DateTime.UtcNow.AddMilliseconds(250);
        bool idle = !TestRunner.Running && Current.ProgramState == ProgramState.Entry && Current.Game == null &&
            !LongEventHandler.AnyEventNowOrWaiting;
        bool unrelated = Current.ProgramState == ProgramState.Playing && !RunnerIdentity.Owned(Current.Game);
        string state = TestRunner.Running ? "running" : idle ? "idle" : unrelated ? "unrelated-colony" : "loading";
        string temp = StatusPath + ".tmp";
        File.WriteAllText(temp, JsonSerializer.Serialize(new
        {
            session = token, pid = Process.GetCurrentProcess().Id, state,
            productionHash, developerHash, harnessHash, runtimeHash, heartbeat = DateTimeOffset.UtcNow.ToUnixTimeMilliseconds(),
        }));
        // A launcher may briefly hold the previous status file open while reading on Windows; replacing an open file is
        // refused as a sharing violation or as access denied.
        try { Compat.MoveOverwrite(temp, StatusPath); }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException) { return; }
        if (!idle) idleFor.Reset();
        else if (!idleFor.IsRunning) idleFor.Start();
        if (TestRunner.Running) return;
        if (!File.Exists(RequestPath))
        {
            // Only with no request waiting, so a run sent at the limit is never met by a closing game.
            if (idle && idleFor.Elapsed >= IdleLimit)
            {
                Log.Message(Harness.Settings.LogPrefix + $"Closing: idle at the main menu for {IdleLimit.TotalMinutes:0} min.");
                Root.Shutdown();
            }
            return;
        }
        idleFor.Restart();
        Request request;
        try { request = JsonSerializer.Deserialize<Request>(File.ReadAllText(RequestPath), options); }
        catch (JsonException ex)
        {
            File.Delete(RequestPath);
            Log.Error(Harness.Settings.LogPrefix + "Invalid session request: " + ex.Message);
            return;
        }
        File.Delete(RequestPath);
        if (request?.Session != token) return;
        // Honoured in any state: the launcher checks idleness before sending, and the state can change in the 250 ms since;
        // a dropped close left the game open with the launcher reporting a failure.
        if (request.Command == "close")
        {
            Root.Shutdown();
            return;
        }
        if (request.Command != "run" || string.IsNullOrEmpty(request.RunId) || Path.GetFileName(request.RunId) != request.RunId) return;
        var run = new RunRequest { Batch = request.Batch, Seed = request.Seed, Origin = "session", DeadlineUtcMs = request.DeadlineUtcMs,
            Cases = request.Cases ?? new() };
        if (!idle)
        {
            LaunchArguments.WriteRefusal(run, "session is no longer idle at the main menu", request.RunId);
            return;
        }
        string refusal = TestRunner.Start(run, request.RunId);
        if (refusal != null) LaunchArguments.WriteRefusal(run, refusal, request.RunId);
    }
}
