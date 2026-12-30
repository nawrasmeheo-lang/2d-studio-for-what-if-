class ExampleAddon:
    def start(self, context):
        self.context = context

    def tick(self, frame):
        return {"frame": frame}

    def stop(self):
        self.context = None


def create_addon():
    return ExampleAddon()
