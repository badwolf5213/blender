// SPDX-License-Identifier: GPL-2.0-or-later
using System;
using System.Drawing;
using System.Runtime.InteropServices;
using System.Text;
using System.Windows.Forms;

internal static class AliceCredentials {
    const string Target = "Aurora Systems/Aurora Nexus/Alice/OpenAI";
    [StructLayout(LayoutKind.Sequential, CharSet=CharSet.Unicode)]
    struct Credential {
        public uint Flags, Type;
        public string TargetName, Comment;
        public System.Runtime.InteropServices.ComTypes.FILETIME LastWritten;
        public uint CredentialBlobSize;
        public IntPtr CredentialBlob;
        public uint Persist, AttributeCount;
        public IntPtr Attributes;
        public string TargetAlias, UserName;
    }
    [DllImport("advapi32.dll", EntryPoint="CredWriteW", CharSet=CharSet.Unicode, SetLastError=true)]
    static extern bool CredWrite(ref Credential credential, uint flags);
    [DllImport("advapi32.dll", EntryPoint="CredReadW", CharSet=CharSet.Unicode, SetLastError=true)]
    static extern bool CredRead(string target, uint type, uint flags, out IntPtr credential);
    [DllImport("advapi32.dll", EntryPoint="CredDeleteW", CharSet=CharSet.Unicode, SetLastError=true)]
    static extern bool CredDelete(string target, uint type, uint flags);
    [DllImport("advapi32.dll")]
    static extern void CredFree(IntPtr buffer);
    static bool Exists() {
        IntPtr p;
        if(!CredRead(Target,1,0,out p)) return false;
        CredFree(p); return true;
    }
    static void Save(string target,string key) {
        byte[] bytes=Encoding.UTF8.GetBytes(key);
        IntPtr p=Marshal.AllocHGlobal(bytes.Length);
        try {
            Marshal.Copy(bytes,0,p,bytes.Length);
            var item=new Credential { Type=1, TargetName=target, UserName="OpenAI", CredentialBlobSize=(uint)bytes.Length, CredentialBlob=p, Persist=2 };
            if(!CredWrite(ref item,0)) throw new System.ComponentModel.Win32Exception(Marshal.GetLastWin32Error());
        } finally {
            Array.Clear(bytes,0,bytes.Length);
            for(int i=0;i<bytes.Length;i++) Marshal.WriteByte(p,i,0);
            Marshal.FreeHGlobal(p);
        }
    }
    internal static int SelfTest() {
        string target=Target+"/CI-"+Guid.NewGuid().ToString("N");
        try {
            Save(target,"sk-test-not-a-real-credential");
            IntPtr p;
            if(!CredRead(target,1,0,out p)) return 1;
            try {
                var item=(Credential)Marshal.PtrToStructure(p,typeof(Credential));
                byte[] bytes=new byte[item.CredentialBlobSize];
                Marshal.Copy(item.CredentialBlob,bytes,0,bytes.Length);
                if(Encoding.UTF8.GetString(bytes)!="sk-test-not-a-real-credential") return 1;
            } finally { CredFree(p); }
            return CredDelete(target,1,0)?0:1;
        } finally { CredDelete(target,1,0); }
    }
    internal static int Configure() {
        Application.EnableVisualStyles();
        using(var form=new Form()) {
            form.Text="Aurora Nexus - Connect Alice";
            form.StartPosition=FormStartPosition.CenterScreen;
            form.ClientSize=new Size(540,255);
            form.FormBorderStyle=FormBorderStyle.FixedDialog;
            form.MaximizeBox=false; form.MinimizeBox=false;
            var title=new Label{Text="Connect Alice to OpenAI",Font=new Font("Segoe UI",15,FontStyle.Bold),Location=new Point(20,16),AutoSize=true};
            var info=new Label{Text="Paste your OpenAI secret API key. It is stored in your Windows\nCredential Manager, not in the installer, project files or GitHub.\nAPI usage may be billed separately from your ChatGPT subscription.",Location=new Point(20,54),Size=new Size(500,65)};
            var status=new Label{Text=Exists()?"A saved key already exists. Leave blank to keep it.":"No key saved yet. You can skip and configure Alice later.",Location=new Point(20,124),Size=new Size(500,22)};
            var field=new TextBox{Location=new Point(20,150),Size=new Size(500,25),UseSystemPasswordChar=true,MaxLength=2048};
            var get=new LinkLabel{Text="Create a key at platform.openai.com",Location=new Point(20,183),AutoSize=true};
            get.LinkClicked+=(s,e)=>{try{System.Diagnostics.Process.Start(new System.Diagnostics.ProcessStartInfo("https://platform.openai.com/api-keys"){UseShellExecute=true});}catch{}};
            var save=new Button{Text="Save key",Location=new Point(20,217),Size=new Size(110,28)};
            var remove=new Button{Text="Remove saved key",Location=new Point(145,217),Size=new Size(150,28)};
            var skip=new Button{Text="Skip / keep existing",Location=new Point(365,217),Size=new Size(155,28),DialogResult=DialogResult.Cancel};
            save.Click+=(s,e)=>{
                string key=field.Text.Trim();
                if(!key.StartsWith("sk-") || key.Length<20 || key.IndexOfAny(new[]{' ','\r','\n','\t'})>=0) {
                    MessageBox.Show(form,"Enter the full secret API key (starts with sk-).","Alice",MessageBoxButtons.OK,MessageBoxIcon.Warning);return;
                }
                try { Save(Target,key); field.Clear(); form.DialogResult=DialogResult.OK; form.Close(); }
                catch { MessageBox.Show(form,"Windows could not store the key. Please try again.","Alice",MessageBoxButtons.OK,MessageBoxIcon.Error); }
            };
            remove.Click+=(s,e)=>{
                if(MessageBox.Show(form,"Remove Alice's saved key from Windows?","Alice",MessageBoxButtons.YesNo)!=DialogResult.Yes)return;
                if(CredDelete(Target,1,0)||Marshal.GetLastWin32Error()==1168) {field.Clear();form.DialogResult=DialogResult.OK;form.Close();}
                else MessageBox.Show(form,"Windows could not remove the key.","Alice");
            };
            form.Controls.AddRange(new Control[]{title,info,status,field,get,save,remove,skip});
            form.AcceptButton=save;form.CancelButton=skip;
            form.ShowDialog();field.Clear();return 0;
        }
    }
}
