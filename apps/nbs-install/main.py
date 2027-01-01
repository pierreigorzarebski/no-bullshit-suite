from package_panel import Browser


class Install(Browser):
    def __init__(self, folder=None):
        super().__init__("install", folder)


if __name__ == "__main__":
    Install().run()
