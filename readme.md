# **How to Run the Project**

## **1. Install Backend Requirements**

Go to the backend folder:

```
cd backend
```

Install dependencies:

```
pip install -r requirements.txt
```

---

## **2. Add the Model File**

Place your model file here:

```
artifacts/best.pt
```

Make sure the path in `server.py` matches this location.

---

## **3. Start the Backend Server**

Run the FastAPI WebSocket server:

```
uvicorn server:app --host 0.0.0.0 --port 8000
```

Your WebSocket URL will be:

```
ws://localhost:8000/ws
```

---

## **4. Start the Frontend**

Go to the frontend folder:

```
cd frontend
```

Install React dependencies:

```
npm install
```

Start the React app:

```
npm start
```

Frontend runs at:

```
http://localhost:3000
```