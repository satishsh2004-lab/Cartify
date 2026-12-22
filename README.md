# 🛒 Cartify – AI-Integrated E-Commerce Website

Welcome to **Cartify**! This project is a full-stack e-commerce web application developed using React.js, Django REST Framework, and MySQL. It provides a smooth online shopping experience with product browsing, cart management, secure authentication, payment integration, order tracking, and chatbot assistance.

## 🚀 Features

- 🔐 User registration and login with JWT authentication
- 🛍️ Product browsing and product details
- 🔎 Product search and category filtering
- ↕️ Price sorting and pagination
- 🛒 Shopping cart management
- ❤️ Wishlist functionality
- 💳 Razorpay payment integration
- 💵 Cash on Delivery (COD)
- 🎟️ Coupon codes and discount management
- 📦 Order placement and order tracking
- 🧾 PDF invoice generation and download
- 🤖 Interactive chatbot assistance
- 🛠️ Admin order and coupon management
- 📱 Responsive design for desktop, tablet, and mobile

## 🧰 Technologies Used

**Frontend**
- React.js
- JavaScript
- HTML5
- CSS3
- Axios
- React Router

**Backend**
- Python
- Django
- Django REST Framework
- MySQL
- JWT Authentication

**APIs & Tools**
- Razorpay Payment Gateway
- Unsplash API
- ReportLab
- Git and GitHub
- VS Code

## 📸 Screenshots

Screenshots of the Cartify application will be added here.

## 🏗️ Project Structure

```text
Cartify/
│
├── backend/
│   ├── accounts/
│   ├── chatbot/
│   ├── config/
│   ├── orders/
│   ├── products/
│   └── manage.py
│
├── frontend/
│   ├── public/
│   └── src/
│       ├── auth/
│       ├── components/
│       ├── services/
│       ├── App.jsx
│       └── main.jsx
│
├── .env.example
├── .gitignore
└── README.md
```

## ⚙️ Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/satishsh2004-lab/Cartify.git
cd Cartify
```

### 2. Backend Setup

```bash
cd backend
python -m venv venv
venv\Scripts\activate
```

Install the required Python packages and configure your MySQL database and environment variables.

Run database migrations:

```bash
python manage.py migrate
```

Start the backend:

```bash
python manage.py runserver
```

### 3. Frontend Setup

Open another terminal:

```bash
cd Cartify/frontend
npm install
npm run dev
```

Open the frontend at:

http://localhost:5173/

## 🔮 Future Enhancements

- ☁️ AWS deployment
- 📊 Advanced analytics and reporting
- ✨ Improved product recommendations
- 🤖 Enhanced chatbot capabilities

## 👨‍💻 Developer

**Satish Hittalamani**

- GitHub: [satishsh2004-lab](https://github.com/satishsh2004-lab)
- Project Repository: [Cartify](https://github.com/satishsh2004-lab/Cartify)

---

⭐ If you find this project interesting, consider giving the repository a star!

**Cartify – Simplifying Your Online Shopping Experience.**
