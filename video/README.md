# 制作竖屏循环视频

编译应用可直接使用[已渲染的视频](../project/res/raw/loop.mp4)。这里的步骤仅用于重新制作成片。跟踪数据与原片的前 660 帧及画面坐标对应，替换为其他素材时需要重新校准。

| 文件 | 作用 |
| --- | --- |
| [render23.py](render23.py)、[portrait.py](portrait.py) | 逐帧合成、竖屏构图、星空延展和编码 |
| [animate.py](animate.py)、[mattes.py](mattes.py) | 分离发丝并处理遮挡 |
| [rightlock.py](rightlock.py) | 沿原片中脸旁两缕细发的交叉点向外跟踪发束下缘。银发在白肩带前方卷起，发束下方的投影随发丝移动，蝶翼和火焰由后续步骤统一合成 |
| [whole17.py](whole17.py) | 分离前景手和背景。前景手、指甲和戒指随身体起伏，整只手保持同一组运动轨迹 |
| [folded.py](folded.py) | 画面右侧的白肩带从银发下方越过左肩，在肩前系结。降低缎带和肩结的高光与描线反差，保留肩结对下层衣料的遮挡。肩带从结下略向画面右下方延伸，缝入同侧裙身的上缘。肩带下端随裙身起伏，裙口和接缝始终藏在前景手后方。紫色内衬与肩带分开绘制。画面右侧的腋线从蝴蝶结下方沿上臂向右下弯，末端和浅红色阴影收进紫色内衬，随肩部起伏。肩头的衣缘向外展开，内衬、袖褶和手掌下的滚边共用同一条曲线，在前景手后方收回原位。左肘下沉，前臂斜向胸前，掌心轻贴衣料。左手四指沿掌指关节的弧线向左下方收拢，拇指从前景手上方探出。食指和小指的末节分别叠在中指和无名指后方，前景手下方只露出两个错开的指尖。手指随呼吸起伏。胸前左手的轮廓、甲面和投影随衣料的亮部淡化，效果从指尖到手腕逐渐减弱。前景手单独合成，保留清晰边缘。银蓝色袖口包住前臂，深蓝衣褶上的反光和细微色差随布料移动 |
| [oversleeve.py](oversleeve.py) | 画面右侧的宽松外袖从银发下方沿肩头展开，经过前景手指后方，在肘侧鼓起并向下垂落。肩头跟随肩部，袖身和下摆分别参考 4 帧和 9 帧前的呼吸幅度，越靠近下摆，起伏越缓。先分离前景手，再画外袖，最后依次叠加银发、肩结、屈臂、蝴蝶与火焰、前景手。袖面保留蓝紫色的中间色调、下摆暗部和绣边 |
| [textiles.py](textiles.py) | 紫色内衬的翻折和滚边、菱形扣、肩结、深蓝袖口的暗纹和白色荷叶边。衣料细节随各自的图层移动，前景头发和手掌遮住相应区域。袖口花型按原片可见轮廓简化绘制。 |
| [uncovered.py](uncovered.py)、[brooch.py](brooch.py) | 补画前景手遮住的领口、侧缝、衣褶和胸针，分别跟随布料及胸针移动 |
| [skin16.py](skin16.py) | 在前景手的局部坐标中绘制掌纹、指节明暗、戒指切面与火光反射 |
| [blink18.py](blink18.py) | 眼睑轮廓与眨眼节奏 |
| [cheeks19.py](cheeks19.py)、[portrait20.py](portrait20.py) | 下颌、颈部与眉毛的轮廓。先清理旧发丝留下的青色边缘，让下颌投影过渡到随呼吸移动的肩部。颈饰的遮罩止于颈侧，保留锁骨处原有的明暗过渡 |
| [clean23.py](clean23.py) | 保留原片画面左侧从腋下延伸到白色荷叶边的细线和浅红色投影。清理肩带上的杂线时避开这条轮廓。两侧肩带随身体起伏，保留发丝和双手的遮挡。直接从未经重绘的当前帧提取蝶翼、火焰和火星，排除原有衣料的反光。按蝶翼和火焰的轮廓与亮度生成贴近边缘的柔光。先叠加柔光，再合成清晰的蝶翼和火焰。点火时清理透进火光的旧衣缘，保留前景手掌上的反光 |
| [verify3.py](verify3.py) | 跟踪前景手的五个指尖、两枚戒指，以及胸前左手露出的拇指、中指和无名指。隐藏前景手时还检查左手食指近节轮廓、手腕、袖口和外袖。逐帧检查画面左侧腋线的连续性、上端与下端的深浅差别及相邻帧位移。右侧腋线以肩结为参照，在火光和蝴蝶未遮挡时检查走向、位置、反差和相邻帧位移。检查肩部露出的皮肤、紫色内衬、指缝间的外袖轮廓和下垂的绣边。另检查银发与白肩带交界的描线、左肩蝴蝶结、发束和两侧肩带的连续性，以及左肩带下段的走向、描线间距与对比度、飞入时的蝶翼、火焰亮部、两者边缘的光晕衰减、后方袖面颜色及睁眼时的瞳孔位移 |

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

`eye.py` 从原片生成眼部缓存 `eye.npy`，约 350 MiB。样片程序会额外检查第 0 帧。检查当前目录里的 `arm_*.png`、`proof23_*.png` 和右侧发束特写 `rightlock_*.png` 后，可继续执行下列完整渲染命令。脚本按当前工作目录读取跟踪数据并写入 `whole23.mp4`，请保持在 `video` 目录中。

```powershell
python -X utf8 -u render23.py $ff $src .
if ($LASTEXITCODE -ne 0) { throw 'Render failed' }
& $ff -v error -xerror -i whole23.mp4 -c:v copy -bsf:v 'h264_metadata=sample_aspect_ratio=1/1:colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1' -color_primaries bt709 -color_trc bt709 -colorspace bt709 -movflags +faststart -y loop.mp4
if ($LASTEXITCODE -ne 0) { throw 'Mux failed' }
python -X utf8 verify3.py $ff .\loop.mp4
& $ff -v error -ss 4.15 -i loop.mp4 -frames:v 1 -vf 'scale=360:800:flags=lanczos:in_color_matrix=bt709' -y preview.png
```

默认输出双手画面，靠近镜头的手位于胸前左手和袖口之前。需要单独查看胸前左手时，给 `proof23.py` 或 `render23.py` 追加 `--hide-near-hand`。校验单手视频时也给 `verify3.py` 追加同一参数。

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
