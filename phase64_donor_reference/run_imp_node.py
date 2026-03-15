from imp_node_engine import IMPNodeEngine
from hive_app import HiveApp

def main():
    engine = IMPNodeEngine()
    app = HiveApp(engine)
    app.mainloop()

if __name__ == "__main__":
    main()
