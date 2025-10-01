import sys
import requests
import pymysql
from datetime import datetime
from PyQt5.QtWidgets import QApplication, QWidget, QLabel, QLineEdit, QVBoxLayout, QPushButton
from PyQt5.QtCore import Qt

# Database config - change these for your setup
DB_HOST = 'localhost'
DB_USER = 'root'
DB_PASS = ''
DB_NAME = 'weather_app'
DB_PORT = 3306


class WeatherDB:
    def __init__(self):
        self.host = DB_HOST
        self.user = DB_USER
        self.password = DB_PASS
        self.database = DB_NAME
        self.port = DB_PORT
        self.setup_db()

    def connect(self):
        return pymysql.connect(host=self.host, user=self.user, password=self.password,
                               database=self.database, port=self.port, charset='utf8mb4')

    def setup_db(self):
        try:
            conn = pymysql.connect(host=self.host, user=self.user, password=self.password, port=self.port)
            cursor = conn.cursor()
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS {self.database}")
            conn.close()
        except:
            pass
        try:
            conn = self.connect()
            cursor = conn.cursor()
            cursor.execute("SHOW TABLES LIKE 'weather_data'")
            table_exists = cursor.fetchone()

            if not table_exists:
                cursor.execute("""
                    CREATE TABLE weather_data (
                        id INT AUTO_INCREMENT PRIMARY KEY,
                        city VARCHAR(100),
                        temperature DECIMAL(5,1),
                        picture VARCHAR(10),
                        description VARCHAR(200),
                        saved_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        INDEX(city)
                    )
                """)
            else:
                cursor.execute("DESCRIBE weather_data")
                columns = [row[0] for row in cursor.fetchall()]
                if 'temperature' not in columns:
                    cursor.execute("ALTER TABLE weather_data ADD COLUMN temperature DECIMAL(5,1)")
                if 'picture' not in columns:
                    cursor.execute("ALTER TABLE weather_data ADD COLUMN picture VARCHAR(10)")
                if 'description' not in columns:
                    cursor.execute("ALTER TABLE weather_data ADD COLUMN description VARCHAR(200)")
                if 'saved_at' not in columns:
                    cursor.execute("ALTER TABLE weather_data ADD COLUMN saved_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP")
                if 'city' not in columns:
                    cursor.execute("ALTER TABLE weather_data ADD COLUMN city VARCHAR(100)")

            conn.commit()
            conn.close()
        except Exception as e:
            print("DB setup failed:", str(e))

    def save_weather(self, city, temp_c, emoji, desc):
        try:
            conn = self.connect()
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM weather_data WHERE city = %s", (city.lower(),))
            existing = cursor.fetchone()

            if existing:
                cursor.execute("""
                    UPDATE weather_data 
                    SET temperature = %s, picture = %s, description = %s, saved_at = %s
                    WHERE city = %s
                """, (temp_c, emoji, desc, datetime.now(), city.lower()))
            else:
                cursor.execute("""
                    INSERT INTO weather_data (city, temperature, picture, description, saved_at)
                    VALUES (%s, %s, %s, %s, %s)
                """, (city.lower(), temp_c, emoji, desc, datetime.now()))

            conn.commit()
            conn.close()
            return True
        except:
            return False

    def get_weather(self, city):
        try:
            conn = self.connect()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT temperature, picture, description, saved_at 
                FROM weather_data WHERE city = %s
            """, (city.lower(),))
            result = cursor.fetchone()
            conn.close()
            return result
        except:
            return None


class WeatherApp(QWidget):
    def __init__(self):
        super().__init__()
        try:
            self.db = WeatherDB()
        except:
            print("Warning: Database connection failed")
            self.db = None

        self.city_label = QLabel("Enter city name: ", self)
        self.city_input = QLineEdit(self)
        self.get_weather_button = QPushButton("Get Weather", self)
        self.temperature_label = QLabel(self)
        self.emoji_label = QLabel(self)
        self.description_label = QLabel(self)
        self.initUI()

    def initUI(self):
        self.setWindowTitle("Weather App")

        vbox = QVBoxLayout()
        vbox.addWidget(self.city_label)
        vbox.addWidget(self.city_input)
        vbox.addWidget(self.get_weather_button)
        vbox.addWidget(self.temperature_label)
        vbox.addWidget(self.emoji_label)
        vbox.addWidget(self.description_label)

        self.setLayout(vbox)

        self.city_label.setAlignment(Qt.AlignCenter)
        self.city_input.setAlignment(Qt.AlignCenter)
        self.temperature_label.setAlignment(Qt.AlignCenter)
        self.emoji_label.setAlignment(Qt.AlignCenter)
        self.description_label.setAlignment(Qt.AlignCenter)

        self.city_label.setObjectName("city_label")
        self.city_input.setObjectName("city_input")
        self.get_weather_button.setObjectName("get_weather_button")
        self.temperature_label.setObjectName("temperature_label")
        self.emoji_label.setObjectName("emoji_label")
        self.description_label.setObjectName("description_label")

        self.setStyleSheet("""
             QLabel,QPushButton{
                font-family: calibri;
             }
             QLabel#city_label{
                font-size: 40px;
                font-style: italic;
             }
             QLineEdit#city_input{
                font-size: 40px;
             }
             QPushButton#get_weather_button{
                font-size: 30px;
                font-weight: bold;
             }
             QLabel#temperature_label{
                font-size: 75px;
             }
             QLabel#emoji_label{
                font-size: 100px;
                font-family: Segoe UI emoji;
             }
             QLabel#description_label{
                font-size: 50px;
             }
        """)

        self.get_weather_button.clicked.connect(self.get_weather)

    def get_weather(self):

        api_key = "f93278a2bb418a037b8647795728594e"
        city = self.city_input.text()
        url = f"https://api.openweathermap.org/data/2.5/weather?q={city}&appid={api_key}"

        try:
            response = requests.get(url)
            response.raise_for_status()
            data = response.json()

            if data["cod"] == 200:
                if self.db:
                    temperature_k = data["main"]["temp"]
                    temperature_c = round(temperature_k - 273.15, 1)
                    weather_id = data["weather"][0]["id"]
                    weather_description = data["weather"][0]["description"]
                    emoji = self.get_weather_picture(weather_id)
                    self.db.save_weather(city, temperature_c, emoji, weather_description)

                self.display_weather(data)

        except requests.exceptions.HTTPError as http_error:
            if self.db:
                cached = self.db.get_weather(city)
                if cached:
                    temp_c, emoji, description, saved_time = cached
                    fake_data = {
                        "main": {"temp": temp_c + 273.15},
                        "weather": [{"id": self.get_weather_id_from_emoji(emoji), "description": description}]
                    }
                    self.display_weather(fake_data)
                    return

            match response.status_code:
                case 400:
                    self.display_error("Bad Request\n Please check your input")
                case 401:
                    self.display_error("Unauthorized\n Invalid API key")
                case 403:
                    self.display_error("Forbidden\n Access is denied")
                case 404:
                    self.display_error("Not found\n City not found")
                case 500:
                    self.display_error("Internal server error\n Please try again later")
                case 502:
                    self.display_error("Bad Gateway\n Invalid response from the server")
                case 503:
                    self.display_error("Service Unavailable\n Server is down")
                case 504:
                    self.display_error("Gateway Timeout\n No response from the server")
                case _:
                    self.display_error(f"HTTP Error occured\n{http_error}")
        except requests.exceptions.ConnectionError:
            if self.db:
                cached = self.db.get_weather(city)
                if cached:
                    temp_c, emoji, description, saved_time = cached
                    fake_data = {
                        "main": {"temp": temp_c + 273.15},
                        "weather": [{"id": self.get_weather_id_from_emoji(emoji), "description": description}]
                    }
                    self.display_weather(fake_data)
                    return
            self.display_error("Connection Error:\nCheck your internet connection")
        except requests.exceptions.Timeout:
            if self.db:
                cached = self.db.get_weather(city)
                if cached:
                    temp_c, emoji, description, saved_time = cached
                    fake_data = {
                        "main": {"temp": temp_c + 273.15},
                        "weather": [{"id": self.get_weather_id_from_emoji(emoji), "description": description}]
                    }
                    self.display_weather(fake_data)
                    return
            self.display_error("Timeout Error:\nThe Request is timed out")
        except requests.exceptions.TooManyRedirects:
            if self.db:
                cached = self.db.get_weather(city)
                if cached:
                    temp_c, emoji, description, saved_time = cached
                    fake_data = {
                        "main": {"temp": temp_c + 273.15},
                        "weather": [{"id": self.get_weather_id_from_emoji(emoji), "description": description}]
                    }
                    self.display_weather(fake_data)
                    return
            self.display_error("Too many Redirects:\nCheck the URL")
        except requests.exceptions.RequestException as req_error:
            if self.db:
                cached = self.db.get_weather(city)
                if cached:
                    temp_c, emoji, description, saved_time = cached
                    fake_data = {
                        "main": {"temp": temp_c + 273.15},
                        "weather": [{"id": self.get_weather_id_from_emoji(emoji), "description": description}]
                    }
                    self.display_weather(fake_data)
                    return
            self.display_error(f"Request Error:\n{req_error}")

    def get_weather_id_from_emoji(self, emoji):
        emoji_map = {
            "⛈️": 230, "⛅": 300, "🌧️": 500, "❄️": 600,
            "🌫️": 700, "🌋": 762, "🌀": 771, "🌪️": 781,
            "☀️": 800, "☁️": 801
        }
        return emoji_map.get(emoji, 800)

    def display_error(self, message):
        self.temperature_label.setStyleSheet("font-size: 30px")
        self.temperature_label.setText(message)
        self.emoji_label.clear()
        self.description_label.clear()

    def display_weather(self, data):
        self.temperature_label.setStyleSheet("font-size: 75px")
        temperature_k = data["main"]["temp"]
        temperature_c = temperature_k - 273.15
        temperature_f = (temperature_k * 9 / 5) - 459.67
        weather_id = data["weather"][0]["id"]
        weather_description = data["weather"][0]["description"]

        self.temperature_label.setText(f"{temperature_c:.0f}°C")
        self.emoji_label.setText(self.get_weather_picture(weather_id))
        self.description_label.setText(weather_description)

    @staticmethod
    def get_weather_picture(weather_id):

        if 200 <= weather_id <= 232:
            return "⛈️"
        elif 300 <= weather_id <= 321:
            return "⛅"
        elif 500 <= weather_id <= 531:
            return "🌧️"
        elif 600 <= weather_id <= 622:
            return "❄️"
        elif 700 <= weather_id <= 741:
            return "🌫️"
        elif weather_id == 762:
            return "🌋"
        elif weather_id == 771:
            return "🌀"
        elif weather_id == 781:
            return "🌪️"
        elif weather_id == 800:
            return "☀️"
        elif 801 <= weather_id <= 804:
            return "☁️"
        else:
            return ""


if __name__ == "__main__":
    app = QApplication(sys.argv)
    weather_app = WeatherApp()
    weather_app.show()
    sys.exit(app.exec_())