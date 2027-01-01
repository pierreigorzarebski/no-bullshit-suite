from package_panel import Browser


class Uninstall(Browser):
    def __init__(self, folder=None):
        super().__init__("uninstall", folder)


if __name__ == "__main__":
    Uninstall().run()
