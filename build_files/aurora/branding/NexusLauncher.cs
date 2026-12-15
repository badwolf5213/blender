// SPDX-License-Identifier: GPL-2.0-or-later
using System;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Text;
[assembly: AssemblyTitle("Aurora Nexus")]
[assembly: AssemblyProduct("Aurora Nexus")]
[assembly: AssemblyDescription("AI-Powered 3D Creation Studio")]
[assembly: AssemblyCompany("Aurora Systems")]
[assembly: AssemblyVersion("1.0.0.0")]
[assembly: AssemblyFileVersion("1.0.0.0")]
[assembly: AssemblyCopyright("Aurora Systems; Blender engine retains upstream copyright and GPL notices")]
internal static class NexusLauncher {
    static string Quote(string s) {
        var b = new StringBuilder("\""); int slashes = 0;
        foreach(char c in s) {
            if(c == '\\') { slashes++; continue; }
            if(c == '"') { b.Append('\\', slashes*2+1); b.Append(c); }
            else { b.Append('\\', slashes); b.Append(c); }
            slashes=0;
        }
        b.Append('\\', slashes*2); b.Append('"'); return b.ToString();
    }
    [STAThread]
    static int Main(string[] args) {
        if(args.Length==1 && args[0]=="--configure-alice") return AliceCredentials.Configure();
        if(args.Length==1 && args[0]=="--test-alice-credentials") return AliceCredentials.SelfTest();
        string root = AppDomain.CurrentDomain.BaseDirectory;
        string config = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), "Aurora Systems", "Aurora Nexus", "5.3");
        Directory.CreateDirectory(config);
        var info = new ProcessStartInfo(Path.Combine(root, "blender.exe"));
        info.UseShellExecute = false;
        info.WorkingDirectory = Environment.CurrentDirectory;
        foreach(string name in new[]{"BLENDER_USER_CONFIG","BLENDER_USER_SCRIPTS","BLENDER_USER_EXTENSIONS","BLENDER_USER_DATAFILES"})
            info.EnvironmentVariables.Remove(name);
        info.EnvironmentVariables["BLENDER_USER_RESOURCES"] = config;
        info.EnvironmentVariables["BLENDER_CUSTOM_SPLASH"] = Path.Combine(root, "nexus-art", "splash.png");
        info.EnvironmentVariables["AURORA_NEXUS_LAUNCHER"] = "1";
        var cmd = new StringBuilder();
        foreach(string arg in args) { if(cmd.Length>0) cmd.Append(' '); cmd.Append(Quote(arg)); }
        bool background = Array.IndexOf(args,"--background")>=0 || Array.IndexOf(args,"-b")>=0;
        if(!background && !File.Exists(Path.Combine(config,"config","userpref.blend"))) {
            cmd.Append(" --python "); cmd.Append(Quote(Path.Combine(root,"nexus-art","first-run.py")));
        }
        info.Arguments=cmd.ToString();
        string log = Environment.GetEnvironmentVariable("AURORA_NEXUS_TEST_LOG");
        bool capture = background && !String.IsNullOrEmpty(log);
        if(capture) {
            info.RedirectStandardOutput = true;
            info.RedirectStandardError = true;
            info.CreateNoWindow = true;
        }
        try {
            using(var child=Process.Start(info)) {
                if(capture) {
                    var stdout=child.StandardOutput.ReadToEndAsync();
                    var stderr=child.StandardError.ReadToEndAsync();
                    child.WaitForExit();
                    File.WriteAllText(log, stdout.Result + Environment.NewLine + stderr.Result);
                } else child.WaitForExit();
                return child.ExitCode;
            }
        } catch(Exception ex) {
            if(capture) File.WriteAllText(log, ex.ToString());
            Console.Error.WriteLine("Aurora Nexus launch failed: " + ex.Message); return 1;
        }
    }
}
