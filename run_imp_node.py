from hive_app import HiveApp
from imp_node_engine import IMPNodeEngine


def main():
    engine = IMPNodeEngine()
    engine.start()

    try:
        app = HiveApp(engine)
        app.mainloop()
    finally:
        engine.stop()


if __name__ == "__main__":
    main()
