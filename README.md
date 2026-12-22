\# Cartify – AI-Integrated Full Stack E-Commerce Web Application



Cartify is a full-stack e-commerce web application developed using React.js, Django REST Framework, and MySQL. It provides an online shopping experience with product browsing, user authentication, shopping cart, wishlist, order management, payment integration, and chatbot assistance.



\## Features



\### Customer Features

\- User registration and login with JWT authentication.

\- Browse and search products.

\- Filter products by category.

\- Sort products by price.

\- Product pagination and product details.

\- Add products to cart and wishlist.

\- Secure checkout process.

\- Cash on Delivery (COD) and Razorpay payment integration.

\- Apply coupon codes and receive discounts.

\- View order history and track orders.

\- Download PDF invoices.

\- Interactive chatbot assistance.



\### Admin Features

\- Manage customer orders.

\- Update order status.

\- Manage coupons and discounts.

\- Manage products and categories through the backend.



\### Additional Features

\- Responsive user interface for desktop, tablet, and mobile.

\- Product images sourced through Unsplash API with attribution information.

\- REST API architecture.

\- PDF invoice generation using ReportLab.



\## Technologies Used



\*\*Frontend\*\*

\- React.js

\- JavaScript

\- HTML5

\- CSS3

\- Axios

\- React Router



\*\*Backend\*\*

\- Python

\- Django

\- Django REST Framework

\- MySQL

\- JWT Authentication



\*\*Integrations and Tools\*\*

\- Razorpay Payment Gateway

\- Unsplash API

\- ReportLab

\- Git and GitHub

\- VS Code



\## Project Structure



```text

Cartify/

├── backend/

│   ├── accounts/

│   ├── chatbot/

│   ├── config/

│   ├── orders/

│   ├── products/

│   ├── manage.py

│   └── requirements.txt

│

├── frontend/

│   ├── public/

│   ├── src/

│   │   ├── auth/

│   │   ├── components/

│   │   ├── services/

│   │   ├── App.jsx

│   │   └── main.jsx

│   ├── package.json

│   └── vite.config.js

│

├── .env.example

├── .gitignore

└── README.md

```



\## Installation and Setup



\### 1. Clone the Repository



```bash

git clone https://github.com/satishsh2004-lab/Cartify.git

cd Cartify

```



\### 2. Backend Setup



```bash

cd backend

python -m venv venv

venv\\Scripts\\activate

pip install -r requirements.txt

```



Configure the required environment variables using the `.env.example` template.



Create the MySQL database and configure your database credentials.



Run migrations:



```bash

python manage.py migrate

```



Start the Django server:



```bash

python manage.py runserver

```



Backend URL: http://127.0.0.1:8000/



\### 3. Frontend Setup



Open another terminal:



```bash

cd Cartify\\frontend

npm install

npm run dev

```



Frontend URL: http://localhost:5173/



\## Database



Cartify uses MySQL for storing application data, including users, products, orders, and related information.



\## Future Enhancements



\- Deploy the application to AWS.

\- Improve product recommendation capabilities.

\- Enhance chatbot functionality.

\- Add additional payment options.

\- Implement advanced analytics and reporting.



\## Developer



\*\*Developed by:\*\* Darshan Sadalagi



\*\*GitHub:\*\* https://github.com/satishsh2004-lab



\---



\*Cartify – A full-stack e-commerce project built to provide a seamless online shopping experience.\*

