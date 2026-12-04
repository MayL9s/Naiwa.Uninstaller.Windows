# 奶蛙文件删除器 / Naiwa Uninstaller · Windows

> ## 仅供学习使用，禁止商用或以任何形式牟利
>
> 本项目的代码、角色形象、动作帧、音效和打包好的安装包，**只允许学习和个人使用**。
> 不得用于商业用途，不得转卖、付费分发、随付费产品捆绑、用于商业宣传，或以任何形式变现
> （包括但不限于收费下载、会员专属、引流变现、公司内部部署）。
> 角色形象与音效来自上游非商业授权（PolyForm Noncommercial 1.0.0），版权归原作者，
> 详见 [NOTICE-assets.md](NOTICE-assets.md)。
>
> **For study and personal use only. Commercial use, resale, paid distribution, bundling into
> paid products, commercial promotion, or any form of monetization is strictly prohibited.**

把文件拖到它身上，它会走过来、张嘴、咀嚼、吞咽、大笑，然后把文件丢进回收站。不删东西的时候，它就是只趴在桌面上的桌宠。

**Naiwa Uninstaller (Windows)** — drop a file on it and the frog walks over, chews, swallows,
laughs, and the file lands in the Recycle Bin. When it is not eating, it just sits on your
desktop like a pet.

![demo](docs/demo.gif)

![界面](docs/screenshot.png)

A Windows rewrite of the macOS original, built in Python + PySide6 with a Chinese/English UI,
native fullscreen detection, real Recycle Bin deletes and optional autostart.

[![latest release](https://img.shields.io/github/v/release/MayL9s/Naiwa.Uninstaller.Windows?label=download)](https://github.com/MayL9s/Naiwa.Uninstaller.Windows/releases/latest)
[![platform](https://img.shields.io/badge/platform-Windows%2010%20%7C%2011-0078D6)](https://github.com/MayL9s/Naiwa.Uninstaller.Windows/releases/latest)
[![python](https://img.shields.io/badge/python-3.10%2B-3776AB)](https://www.python.org/)
[![license](https://img.shields.io/badge/license-MIT%20(code)%20%2B%20non--commercial%20(art)-red)](NOTICE-assets.md)

## 使用限制（请先读这一节）

**仅供学习使用，禁止商用或以任何形式牟利。**

- 可以：自己用、改代码、非商业地分享，保留出处和许可证。
- 不可以：卖钱、收费下载、放进付费产品或会员权益、随硬件/服务捆绑销售、公司内部署、用于商业宣传或引流。
- 代码是 MIT，但角色形象、动作帧、音效不是 MIT，来自上游的非商业授权（PolyForm Noncommercial 1.0.0）。
- 因此**整个项目（含打包出来的 exe）一律不可商用**，MIT 那部分许可不构成对素材的授权。

素材出处与原始许可证全文见 [NOTICE-assets.md](NOTICE-assets.md)。


## 这是什么

macOS 版「奶蛙文件删除器」的 Windows 重写，用 Python + PySide6 实现，不是把 Mac 程序套壳：
透明置顶窗口、逐帧动画、音效播放、回收站删除、多屏定位都是重新写的。

原版是 Swift + AppKit，只发 Apple 芯片的安装包。


## 功能

- **桌面互动**：单击捧腹大笑（正在笑再点一下停）、双击选文件、拖动、托盘双击回到右下角
- **不打扰**：全屏游戏/视频时自动躲起来，退出后回原位；按奶蛙所在屏幕判断，普通最大化不触发
- **窗口置顶**可以关掉，让它安静待在桌面层
- **设置界面**：开机启动、语言（中文 / English）、大小、置顶、全屏隐藏、声音
- **托盘提示**：第一次启动会提示奶蛙躲在托盘里，双击图标就能叫回来
- **三种喂法**：拖到奶蛙身上 / 点它选文件 / 资源管理器右键「喂给奶蛙」
- **跑步动作**：距离超过 200 像素就用跑步帧（8 帧），近处还是踱步
- **待机小动作**：平时左右散步，偶尔原地转圈（四视图轮播），或者像失控火箭那样窜来窜去（限速，不糊你一脸）
- **彩蛋**：20～40 分钟没人喂，它会蹲下来双手比耶吐舌头
- **待机小动作**：平时左右散步，偶尔原地转圈（四视图轮播），或者像失控火箭那样窜来窜去（限速，不糊你一脸）
- **彩蛋**：20～40 分钟没人喂，它会蹲下来双手比耶吐舌头
- **批量**：一次拖多个文件，排队一个一个吃
- **会认路**：桌面图标直接查坐标，资源管理器里拖出来的用拖拽起点，双屏也会跑到另一块屏去；站到旁边用箭头指着、圈出目标再问「吃掉吗」
- **完整演出**：跑过去 → 指着问 → 张嘴 → 咀嚼（循环音效）→ 吞咽 → 大笑 → 打个嗝抖两下 → 跑回原位继续散步
- **真回收站**：走 `SHFileOperation` + `FOF_ALLOWUNDO`，等价于资源管理器按 Delete，不是不可恢复的粉碎
- **安全边界**：磁盘根目录、Windows、Program Files、用户主目录及其桌面/下载等一级文件夹会被拒绝
- **网络路径提醒**：`\\server\share` 通常进不了回收站，确认气泡里会写明
- **不卡界面**：删除在后台线程执行，删大文件夹时奶蛙照常动
- **托盘 / 右键菜单**：大小（1.2 / 1.5 / 1.9 倍）、静音、开机自启、注册右键菜单
- **多显示器 + 高 DPI**，单实例，支持命令行传路径（`奶蛙文件删除器.exe "D:\a.txt"`）
- **崩溃日志**：`%APPDATA%\NaiwaWin\error.log`


## 设置

右键奶蛙 →「设置…」，或者点托盘图标右键菜单。语言切换后菜单立即生效，不用重启。

![设置](docs/settings_zh.png)

## 运行

### 直接下载

到 [Releases](https://github.com/MayL9s/Naiwa.Uninstaller.Windows/releases/latest) 下最新的包。三个包功能完全一样，只差怎么装：

| 包 | 冷启动 | 说明 |
| --- | --- | --- |
| [安装版](https://github.com/MayL9s/Naiwa.Uninstaller.Windows/releases/latest/download/Naiwa-Uninstaller-1.5-setup-win64.exe) | 约 0.3 秒 | 单个安装包，选目录、开始菜单快捷方式、可选桌面图标/开机启动，控制面板里能卸载 |
| [便携版](https://github.com/MayL9s/Naiwa.Uninstaller.Windows/releases/latest/download/Naiwa-Uninstaller-1.5-portable-win64.exe) | 约 1.2 秒 | 单个 exe，下载直接双击跑，不用解压，不写注册表 |
| [分享版](https://github.com/MayL9s/Naiwa.Uninstaller.Windows/releases/latest/download/Naiwa-Uninstaller-1.5-signed-share-win64.zip) | 约 1.2 秒 | 便携 exe + 自签名证书 + `信任奶蛙证书.bat`，给不方便跑安装包的人 |

校验：`SHA256SUMS.txt` 和安装包一起挂在 Release 上，`certutil -hashfile <文件> SHA256` 对一下。

安装版装到 `%LOCALAPPDATA%\Programs\NaiwaFileDeleter`，不要管理员权限；卸载走「应用和功能」或开始菜单里的「卸载 奶蛙文件删除器」，会问你要不要连设置一起删。
单文件便携版每次启动都要把 43MB 解包到临时目录，安装版省掉这一步，所以快了近 4 倍。

首次运行 Windows 可能提示「未知发布者」或「Windows 已保护你的电脑」：

- 安装包勾上「信任奶蛙的自签名证书」，装完就不再提示；分享包里的 `信任奶蛙证书.bat` 效果一样
- 或者点「更多信息 → 仍要运行」，一样能用

自签名只适合小范围分享。要公开发布，建议购买 OV/EV 代码签名证书，
否则 SmartScreen 会一直拦。

### 浏览器提示「不信任」「已阻止」怎么办

不是病毒，是没买代码签名证书的正常现象。两个原因叠在一起：

1. 证书是我自己签的（`Naiwa File Deleter (Local)`），不在微软/浏览器的受信任列表里；
2. 文件刚上传，没有被足够多人下载过，Edge/Chrome 的 SmartScreen 还没有「信誉」。

点下去就能装，两条路：

- **Edge**：下载条上点「…」→「保留」→ 弹窗里「显示更多」→「仍然保留」
- **Chrome**：下载项右侧「×」旁边箭头 →「保留」；提示危险时进 `chrome://downloads` 选「保留危险文件」
- 装完想彻底不弹：跑安装包时勾上「信任奶蛙的自签名证书」，或者用分享包里的 `信任奶蛙证书.bat`
- 也可以先核对哈希再运行：`certutil -hashfile 文件名 SHA256`，跟 Release 里的 `SHA256SUMS.txt` 对一下

想彻底消除拦截只有两条路：买 OV/EV 代码签名证书（每年几千块），或者等下载量和时间积累出信誉。
在那之前，任何个人开发者发给你的小工具都会遇到这个提示。

### 从源码

```bash
pip install -r requirements.txt
python run.py
```

### 打包

```bash
# 便携版（单文件）
pyinstaller --noconfirm --onefile --windowed --name "奶蛙文件删除器" \
  --icon assets/naiwa.ico --add-data "assets;assets" run.py

# 安装版（onedir，启动快）
pyinstaller --noconfirm --onedir --windowed --name "奶蛙文件删除器" \
  --icon assets/naiwa.ico --add-data "assets;assets" run.py

# 签名（本机自签名证书，Cert:\CurrentUser\My 里那张）
powershell -ExecutionPolicy Bypass -File tools/sign-local.ps1

# 打安装包（需要 Inno Setup 6，ISCC 在 %LOCALAPPDATA%\Programs\Inno Setup 6）
"%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" installer\Naiwa-Uninstaller.iss
```

Windows 命令行里续行符是 `^`，在 PowerShell 里用反引号。安装包输出到 `dist\installer\`。

### 素材

`assets/` 是 3 倍重采样后的帧（330×474），`assets_src/` 是 110×158 的原帧。
需要重新生成时：

```bash
python tools/prepare_assets.py
```

重采样做了 alpha 预乘再 Lanczos 放大 3 倍，避免透明像素把黑边混进轮廓；
放大后对 alpha 做轻微高斯模糊抹掉阶梯感，只对 RGB 轻锐化补细节，运行时再缩到目标尺寸。


## 目录结构

```
run.py                 入口
naiwa/
  main.py              应用启动、托盘、菜单、单实例、崩溃日志
  pet.py               窗口、动画状态机、喂食流程、行走
  bubble.py            对话气泡（独立置顶窗口）
  picker.py            全屏点选层「指一下位置」
  assets.py            帧加载与缩放缓存
  trash.py             回收站删除与安全拦截
  sound.py             winsound 播放
  config.py            配置、开机自启、右键菜单注册
  settings.py          设置窗口
  i18n.py              中英文文案
assets/                角色帧、音效、图标、许可证
assets_src/            原始低分辨率帧
tools/prepare_assets.py  素材重采样
tools/sign-local.ps1     本地自签名（可选）
docs/                  README 用的图
```


## 已知限制

- 只支持 Windows 10 / 11
- 删除后只能从回收站还原，没有内置撤销
- 没有自动更新
- 自签名证书不被 SmartScreen 信任，公开分发仍需购买证书


## 许可

**仅供学习使用，禁止商用或以任何形式牟利。**

| 范围 | 许可 |
| --- | --- |
| 代码（`*.py`、脚本、文档） | MIT，见 [LICENSE](LICENSE) |
| `assets/`、`assets_src/` 里的角色、动作帧、音效 | PolyForm Noncommercial 1.0.0，**仅限非商业** |

整个项目**不能用于商业用途**，包括打包好的 exe、安装包和这里的压缩包。
素材权利不属于本仓库，即使想商用也不能由我转授权——需要自己联系原作者取得许可。


## 致谢

- 演出参考：虾仁苗子《谁能拒绝上班召唤一只奶蛙删文件。》
- 角色素材：[22hewang/naiwa-ultimate](https://github.com/22hewang/naiwa-ultimate) 及上游作者
- macOS 整理版：[nathanskill/naiwa-mac](https://github.com/nathanskill/naiwa-mac)
- 音效：[wang125394/naiwa-file-deleter](https://github.com/wang125394/naiwa-file-deleter)（MIT）
- 交互灵感：[yugh6/Naiwa](https://github.com/yugh6/Naiwa)（仅参考交互设计，未使用其代码与素材）

如果权利人希望停止使用这些素材，请开 issue，会立刻处理。
