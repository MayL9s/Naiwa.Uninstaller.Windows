from __future__ import annotations

LANGUAGES = ("zh", "en")
LANGUAGE_NAMES = {"zh": "简体中文", "en": "English"}

STRINGS: dict[str, dict[str, str]] = {
    "zh": {
        "app.title": "奶蛙文件删除器",
        "menu.feed_file": "喂一个文件…",
        "menu.feed_dir": "喂一个文件夹…",
        "menu.laugh": "捧腹大笑",
        "menu.stop_laugh": "停止大笑",
        "menu.hide": "藏起来",
        "menu.show": "叫奶蛙出来",
        "menu.on_top": "总在最上面",
        "menu.hide_fullscreen": "全屏时自动隐藏",
        "menu.sound": "吃东西有声音",
        "menu.size": "大小",
        "menu.size_small": "小",
        "menu.size_medium": "中",
        "menu.size_large": "大",
        "menu.context": "右键菜单里加「喂给奶蛙」",
        "menu.autostart": "开机自动出现",
        "menu.home": "回到屏幕右下角",
        "menu.settings": "设置…",
        "menu.project": "项目主页",
        "menu.update": "检查更新",
        "menu.about": "关于奶蛙",
        "menu.quit": "退出",
        "bubble.eat_one": "吃掉「{name}」？",
        "bubble.eat_many": "这 {n} 个都吃掉？",
        "bubble.detail_file": "奶蛙会把它移到回收站，还能还原",
        "bubble.detail_folder": "整个文件夹会一起进回收站，还能还原",
        "bubble.detail_network": "网络位置可能进不了回收站，删掉就找不回来了",
        "bubble.detail_batch": "奶蛙会一个一个来，全部进回收站",
        "bubble.detail_skipped": "（另有 {n} 个吃不了，会跳过）",
        "bubble.busy": "奶蛙正忙着吃东西呢",
        "bubble.wait": "等奶蛙咽下去再说",
        "bubble.missing": "找不到这个项目了",
        "bubble.missing_hint": "可能已经被移走或删掉了",
        "bubble.try_another": "换一个文件试试吧",
        "bubble.wait_here": "那奶蛙先在这儿等着",
        "bubble.drag_hint": "把文件拖到它身上也可以",
        "bubble.done_one": "已经进回收站啦",
        "bubble.done_many": "{n} 个都进回收站啦",
        "bubble.done_hint": "反悔的话去回收站捡回来",
        "bubble.fail": "奶蛙吃不下去",
        "bubble.fail_hint": "可能被占用或没有权限",
        "picker.title": "点一下「{name}」在屏幕上的位置",
        "picker.hint": "回车：原地吃掉　·　Esc：算了",
        "welcome.title": "点我选文件，或把文件拖过来",
        "welcome.detail": "按住可以挪位置 · 右键有更多选项",
        "tray.hint": "奶蛙在托盘里，双击图标可以叫它回来",
        "reason.drive_root": "整个磁盘可不能吃呀",
        "reason.protected": "这个位置奶蛙不敢动",
        "reason.home": "这是你的用户文件夹，不能整个吃掉",
        "reason.important": "这个文件夹太重要了，奶蛙不敢吃",
        "reason.cwd": "奶蛙还在这里住着呢",
        "reason.not_found": "原位置已经找不到这个项目了",
        "error.aborted": "操作被取消了",
        "error.still_there": "这个项目没有删掉，可能被占用或没有权限",
        "error.shell": "系统返回错误 {n}，可能被占用或没有权限",
        "error.exception": "系统拒绝了这次操作",
        "dialog.pick_file": "选一个文件喂给奶蛙",
        "dialog.pick_folder": "选一个文件夹喂给奶蛙",
        "dialog.all_files": "所有文件 (*.*)",
        "settings.title": "设置",
        "settings.group_general": "常规",
        "settings.group_look": "外观",
        "settings.group_behavior": "行为",
        "settings.autostart": "开机自动启动",
        "settings.autostart_hint": "登录 Windows 后自动出现",
        "settings.language": "语言",
        "settings.language_hint": "切换后菜单立即更新",
        "settings.size": "大小",
        "settings.on_top": "总在最上面",
        "settings.on_top_hint": "关掉后可以待在普通窗口后面",
        "settings.hide_fullscreen": "全屏时自动隐藏",
        "settings.hide_fullscreen_hint": "看视频、打游戏时不挡画面",
        "settings.sound": "吃东西有声音",
        "settings.sound_hint": "咀嚼、吞咽和笑声",
        "settings.save": "保存",
        "settings.cancel": "取消",
        "settings.autostart_failed": "打包成 exe 并安装后才能设置开机启动。",
        "about.text": (
            "<p style='color:#c0392b'><b>仅供学习使用，禁止商用或以任何形式牟利。</b></p>"
            "<p>奶蛙文件删除器 · Windows</p>"
            "<p>演出参考：虾仁苗子《谁能拒绝上班召唤一只奶蛙删文件。》<br>"
            "角色素材：22hewang/naiwa-ultimate 及上游作者<br>"
            "Mac 整理版：nathanskill/naiwa-mac（99fba8d）<br>"
            "音效：wang125394/naiwa-file-deleter（MIT）</p>"
            "<p>角色与音效按 PolyForm Noncommercial 1.0.0 授权，仅限非商业使用。<br>"
            "代码为 MIT，但整个项目不可商用。</p>"
        ),
    },
    "en": {
        "app.title": "Naiwa File Deleter",
        "menu.feed_file": "Feed a file…",
        "menu.feed_dir": "Feed a folder…",
        "menu.laugh": "Belly laugh",
        "menu.stop_laugh": "Stop laughing",
        "menu.hide": "Hide",
        "menu.show": "Show Naiwa",
        "menu.on_top": "Always on top",
        "menu.hide_fullscreen": "Hide in fullscreen",
        "menu.sound": "Eating sounds",
        "menu.size": "Size",
        "menu.size_small": "Small",
        "menu.size_medium": "Medium",
        "menu.size_large": "Large",
        "menu.context": 'Add "Feed Naiwa" to right-click menu',
        "menu.autostart": "Start with Windows",
        "menu.home": "Back to bottom-right",
        "menu.settings": "Settings…",
        "menu.project": "Project page",
        "menu.update": "Check for updates",
        "menu.about": "About Naiwa",
        "menu.quit": "Quit",
        "bubble.eat_one": "Eat “{name}”?",
        "bubble.eat_many": "Eat all {n} of them?",
        "bubble.detail_file": "It goes to the Recycle Bin, still restorable",
        "bubble.detail_folder": "The whole folder goes to the Recycle Bin",
        "bubble.detail_network": "Network paths may skip the Recycle Bin — this cannot be undone",
        "bubble.detail_batch": "One at a time, all into the Recycle Bin",
        "bubble.detail_skipped": " ({n} more cannot be eaten and will be skipped)",
        "bubble.busy": "Naiwa is busy eating",
        "bubble.wait": "Wait until Naiwa swallows",
        "bubble.missing": "Cannot find that item",
        "bubble.missing_hint": "It may have been moved or deleted",
        "bubble.try_another": "Try another file",
        "bubble.wait_here": "Naiwa will wait here",
        "bubble.drag_hint": "You can also drag files onto it",
        "bubble.done_one": "It's in the Recycle Bin",
        "bubble.done_many": "All {n} are in the Recycle Bin",
        "bubble.done_hint": "Changed your mind? Restore it from the Recycle Bin",
        "bubble.fail": "Naiwa could not eat it",
        "bubble.fail_hint": "It may be in use, or you lack permission",
        "picker.title": "Click where “{name}” is on screen",
        "picker.hint": "Enter: eat here　·　Esc: cancel",
        "welcome.title": "Click me to pick a file, or drop one here",
        "welcome.detail": "Hold to move · Right-click for more",
        "tray.hint": "Naiwa lives in the tray — double-click to bring it back",
        "reason.drive_root": "That is an entire drive",
        "reason.protected": "Naiwa will not touch that location",
        "reason.home": "That is your user folder",
        "reason.important": "That folder is too important",
        "reason.cwd": "Naiwa is running from there",
        "reason.not_found": "It is no longer at that location",
        "error.aborted": "The operation was cancelled",
        "error.still_there": "It was not deleted — in use or permission denied",
        "error.shell": "Windows returned error {n} — in use or permission denied",
        "error.exception": "Windows refused the operation",
        "dialog.pick_file": "Pick a file to feed Naiwa",
        "dialog.pick_folder": "Pick a folder to feed Naiwa",
        "dialog.all_files": "All files (*.*)",
        "settings.title": "Settings",
        "settings.group_general": "General",
        "settings.group_look": "Appearance",
        "settings.group_behavior": "Behavior",
        "settings.autostart": "Start with Windows",
        "settings.autostart_hint": "Appear automatically after you sign in",
        "settings.language": "Language",
        "settings.language_hint": "Menus update immediately",
        "settings.size": "Size",
        "settings.on_top": "Always on top",
        "settings.on_top_hint": "Turn off to let it sit behind windows",
        "settings.hide_fullscreen": "Hide in fullscreen",
        "settings.hide_fullscreen_hint": "Stay out of the way of games and videos",
        "settings.sound": "Eating sounds",
        "settings.sound_hint": "Chewing, gulping and laughing",
        "settings.save": "Save",
        "settings.cancel": "Cancel",
        "settings.autostart_failed": "Install the packaged app to enable this.",
        "about.text": (
            "<p style='color:#c0392b'><b>For study and personal use only — "
            "commercial use or any form of monetization is prohibited.</b></p>"
            "<p>Naiwa File Deleter · Windows</p>"
            "<p>Performance reference: 虾仁苗子《谁能拒绝上班召唤一只奶蛙删文件。》<br>"
            "Character art: 22hewang/naiwa-ultimate and upstream authors<br>"
            "macOS port: nathanskill/naiwa-mac (99fba8d)<br>"
            "Sound effects: wang125394/naiwa-file-deleter (MIT)</p>"
            "<p>Art and sounds are licensed under PolyForm Noncommercial 1.0.0. "
            "Non-commercial use only.<br>Code is MIT, but the project as a whole may not be "
            "used commercially.</p>"
        ),
    },
}


class I18n:
    def __init__(self, lang: str = "zh") -> None:
        self.lang = lang if lang in STRINGS else "zh"

    def set_lang(self, lang: str) -> None:
        if lang in STRINGS:
            self.lang = lang

    def t(self, key: str, **kwargs) -> str:
        table = STRINGS.get(self.lang, STRINGS["zh"])
        text = table.get(key) or STRINGS["zh"].get(key, key)
        if kwargs:
            try:
                text = text.format(**kwargs)
            except Exception:
                pass
        return text
