param([string]$Rom,[string]$Out,[string]$Times="10",[string]$Exe,[switch]$Keep)
Add-Type -AssemblyName System.Drawing
Add-Type @"
using System;using System.Runtime.InteropServices;
public class W{[DllImport("user32.dll")]public static extern bool PrintWindow(IntPtr h,IntPtr d,uint f);
[DllImport("user32.dll")]public static extern bool GetClientRect(IntPtr h,out R r);
[DllImport("user32.dll")]public static extern bool SetProcessDPIAware();
[DllImport("user32.dll")]public static extern bool ShowWindow(IntPtr h,int c);
[DllImport("user32.dll")]public static extern bool IsIconic(IntPtr h);
public struct R{public int l,t,r,b;}}
"@
[W]::SetProcessDPIAware()|Out-Null
$p=Start-Process -FilePath $Exe -ArgumentList "`"$Rom`"" -WorkingDirectory (Split-Path $Exe) -PassThru
$sw=[Diagnostics.Stopwatch]::StartNew()
foreach($t in $Times.Split(',')){
 $w=[double]$t*1000-$sw.ElapsedMilliseconds; if($w -gt 0){Start-Sleep -Milliseconds $w}
 $p.Refresh(); if($p.HasExited){"exited $($p.ExitCode)";break}
 if([W]::IsIconic($p.MainWindowHandle)){[W]::ShowWindow($p.MainWindowHandle,4)|Out-Null;Start-Sleep -Milliseconds 300}
 $r=New-Object W+R; [W]::GetClientRect($p.MainWindowHandle,[ref]$r)|Out-Null
 "t=$t title=$($p.MainWindowTitle) $($r.r)x$($r.b)"
 if($p.MainWindowTitle -notmatch "\["){"the ROM was not loaded"; if($sw.ElapsedMilliseconds -gt 2500){break}}
 if($r.r -gt 0){$b=New-Object Drawing.Bitmap $r.r,$r.b;$g=[Drawing.Graphics]::FromImage($b);$d=$g.GetHdc()
 [W]::PrintWindow($p.MainWindowHandle,$d,3)|Out-Null;$g.ReleaseHdc($d);$b.Save("$Out`_$t.png");$b.Dispose()}
}
if(!$Keep -and !$p.HasExited){$p.CloseMainWindow()|Out-Null; if(!$p.WaitForExit(4000)){Stop-Process -Id $p.Id}}
