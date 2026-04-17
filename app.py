def main() -> None:
    try:
        from soccer_stats.gui import launch
    except ModuleNotFoundError as error:
        if error.name == "tkinter":
            raise SystemExit(
                "当前 Python 环境缺少 tkinter 图形库。"
                "请安装带 Tk 的 Python 3 后再运行本程序。"
            ) from error
        raise
    launch()


if __name__ == "__main__":
    main()
