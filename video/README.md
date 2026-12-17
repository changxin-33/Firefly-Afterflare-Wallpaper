# 制作竖屏循环视频

编译应用可直接使用[已渲染的视频](../project/res/raw/loop.mp4)。这里的步骤仅用于重新制作成片。跟踪数据与原片的前 660 帧及画面坐标对应，替换为其他素材时需要重新校准。

| 文件 | 作用 |
| --- | --- |
| [render23.py](render23.py)、[portrait.py](portrait.py) | 逐帧合成、竖屏构图、星空延展和编码 |
| [animate.py](animate.py)、[mattes.py](mattes.py) | 分离发丝并处理遮挡 |
| [whole17.py](whole17.py) | 前景手掌以整体姿态跟随身体起伏 |
| [blink18.py](blink18.py) | 眼睑轮廓与眨眼节奏 |
| [cheeks19.py](cheeks19.py)、[portrait20.py](portrait20.py) | 下颌、颈部与眉毛的轮廓 |
| [clean23.py](clean23.py) | 清理胸肩线条，保留火焰光效和前景掌缘 |

## 渲染环境

渲染环境使用 Python 3.14.6、NumPy 2.5.1、opencv-python 5.0.0.93 和带 libx264 的 FFmpeg 9.0.2。依赖版本记录在 [requirements.txt](requirements.txt)。以下命令在独立副本中运行更方便，重复运行会更新中间文件和同名成片。将 FFmpeg 加到 PATH，在仓库根目录打开 PowerShell。将环境变量 FIREFLY_SOURCE 指向本地原始视频的完整路径。后续命令在同一个 PowerShell 会话中执行。

```powershell
$src = (Resolve-Path -LiteralPath $env:FIREFLY_SOURCE).Path
Set-Location -LiteralPath .\video
$ff = (Get-Command ffmpeg.exe).Source
python -m pip install -r requirements.txt
python -X utf8 eye.py $ff $src .
python -X utf8 proof23.py $ff $src . 192 314 465
```

`eye.py` 从原片生成眼部缓存 `eye.npy`，约 350 MiB。样片程序会额外检查第 0 帧。检查当前目录里的 `proof23_*.png` 后，可继续执行下列完整渲染命令。脚本按当前工作目录读取跟踪数据并写入 `whole23.mp4`，请保持在 `video` 目录中。

```powershell
python -X utf8 -u render23.py $ff $src .
if ($LASTEXITCODE -ne 0) { throw 'Render failed' }
& $ff -v error -xerror -i whole23.mp4 -c:v copy -bsf:v 'h264_metadata=sample_aspect_ratio=1/1:colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1' -color_primaries bt709 -color_trc bt709 -colorspace bt709 -movflags +faststart -y loop.mp4
if ($LASTEXITCODE -ne 0) { throw 'Mux failed' }
python -X utf8 verify3.py $ff .\loop.mp4
& $ff -v error -ss 4.15 -i loop.mp4 -frames:v 1 -vf 'scale=360:800:flags=lanczos:in_color_matrix=bt709' -y preview.png
```

如需使用新渲染的视频及预览图，请继续在 `video` 目录中执行以下命令。这会覆盖工作副本中的视频和预览图。

```powershell
Copy-Item -LiteralPath .\loop.mp4 -Destination '..\project\res\raw\loop.mp4'
Copy-Item -LiteralPath .\preview.png -Destination '..\project\res\drawable-nodpi\preview.png'
Set-Location ..
python -X utf8 .\build.py
```

## 单独检查动作

下表列出可选的调试入口。运行时请在上面的 PowerShell 会话中切回仓库的 video 目录。先运行 `eye.py`，生成眼部缓存。调试缓存可能占用数 GB 磁盘空间，Git 会忽略这些文件。

| 要检查的内容 | 准备步骤 | 调试入口 |
| --- | --- | --- |
| 眨眼 | 生成 `eye.npy` | `python blink18.py` |
| 发丝和遮罩 | 依次运行 `python prep_left.py $ff $src` 和 `python prep_right.py $ff $src` | `python animate.py` 或 `python mattes.py` |
| 手掌轮廓 | 运行 `python checkhand.py $ff ..\project\res\raw\loop.mp4` | `python hand.py` |

请保留仓库中的 3 个 NPY 文件和 6 个 NPZ 文件。它们记录了角色姿态及轮廓数据，主渲染流程会直接读取。
