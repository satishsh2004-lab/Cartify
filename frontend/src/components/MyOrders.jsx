
import { useEffect, useState } from "react";
import API from "../services/api";
import { Link } from "react-router-dom";
import OrderTracker from "./OrderTracker";

function MyOrders() {
  const [orders, setOrders] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    API.get("orders/my/")
      .then((response) => {
        setOrders(response.data);
        setLoading(false);
      })
      .catch((err) => {
        console.error("MY ORDERS ERROR:", err.response?.data || err);
        setError("Unable to load your orders.");
        setLoading(false);
      });
  }, []);

  if (loading) {
    return <h2>Loading your orders...</h2>;
  }

  if (error) {
    return <p>{error}</p>;
  }

  return (
    <div className="my-orders-container">
      <h1>My Orders</h1>
      <p>View your Cartify purchase history.</p>

      {orders.length === 0 ? (
        <div>
          <h3>No orders found.</h3>
          <Link to="/">Start Shopping</Link>
        </div>
      ) : (
        orders.map((order) => {
          const paymentMethod =
            order.payment_method === "razorpay"
              ? "Razorpay"
              : "Cash on Delivery";

          const paymentStatus =
            order.payment_status === "paid"
              ? "Paid"
              : order.payment_status === "failed"
                ? "Failed"
                : "Pending";

          return (
            <div className="order-info" key={order.id}>
              <h2>Order #{order.id}</h2>

              <p>
                <strong>Date:</strong>{" "}
                {new Date(order.created_at).toLocaleDateString()}
              </p>

              <p>
                <strong>Order Status:</strong> {order.status}
              </p>

              <OrderTracker status={order.status} />

              <p>
                <strong>Payment Method:</strong> {paymentMethod}
              </p>

              <p>
                <strong>Payment Status:</strong>{" "}
                <span
                  className={
                    order.payment_status === "paid"
                      ? "payment-paid"
                      : "payment-pending"
                  }
                >
                  {paymentStatus}
                </span>
              </p>

              <p>
                <strong>Total:</strong> ₹
                {Number(order.total_amount).toFixed(2)}
              </p>

              <h3>Products</h3>

              {order.items?.map((item) => (
                <p key={item.id}>
                  {item.product_name} × {item.quantity}
                </p>
              ))}

              <Link to={`/order-success/${order.id}`}>
                View Order Details
              </Link>
            </div>
          );
        })
      )}

      <Link to="/">Continue Shopping</Link>
    </div>
  );
}

export default MyOrders;
