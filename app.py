from src.retail_dashboard.api import server
from src.retail_dashboard.layout import create_dash_app

dash_app = create_dash_app(server)

if __name__ == "__main__":
    server.run(host="127.0.0.1", port=8050, debug=True)
