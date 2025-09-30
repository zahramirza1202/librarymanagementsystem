# create venv
python3 -m venv venv
source venv/bin/activate

# install
pip install -r requirements.txt

# ensure .env exists, then:
python app.py
# open http://localhost:5001

docker-compose up --build
# open http://localhost:5001

Sample admin creds
	•	email: admin@example.com
	•	password: adminpass