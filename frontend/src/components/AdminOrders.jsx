
import { useEffect, useState } from "react";
import API from "../services/api";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
function AdminOrders() {
  const [orders, setOrders] = useState([]);
  const totalOrders = orders.length;

const pendingOrders = orders.filter(
  (order) => order.status === "pending"
).length;

const shippedOrders = orders.filter(
  (order) => order.status === "shipped"
).length;

const totalRevenue = orders
  .filter((order) => order.status !== "cancelled")
  .reduce(
    (total, order) => total + Number(order.total_amount),
    0
  );
  const statusCounts = [
  {
    status: "Pending",
    count: orders.filter((o) => o.status === "pending").length,
  },
  {
    status: "Confirmed",
    count: orders.filter((o) => o.status === "confirmed").length,
  },
  {
    status: "Shipped",
    count: orders.filter((o) => o.status === "shipped").length,
  },
  {
    status: "Delivered",
    count: orders.filter((o) => o.status === "delivered").length,
  },
  {
    status: "Cancelled",
    count: orders.filter((o) => o.status === "cancelled").length,
  },
];
    const monthlySales = Array.from({ length: 6 }, (_, index) => {
  const date = new Date();
  date.setDate(1);
  date.setMonth(date.getMonth() - (5 - index));

  const month = date.toLocaleString("en-IN", {
    month: "short",
  });

  const year = date.getFullYear();

  const revenue = orders
    .filter((order) => {
      const orderDate = new Date(order.created_at);

      return (
        orderDate.getMonth() === date.getMonth() &&
        orderDate.getFullYear() === year &&
        order.status !== "cancelled"
      );
    })
    .reduce(
      (total, order) => total + Number(order.total_amount),
      0
    );

  return {
    month: `${month} ${year}`,
    revenue,
  };
});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [updatingId, setUpdatingId] = useState(null);

  const fetchOrders = async () => {
    try {
      const response = await API.get("orders/admin/");
      setOrders(response.data);
      setError("");
    } catch (err) {
      console.error(err.response?.data || err);
      setError("Unable to load orders. Check admin permissions.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchOrders();
  }, []);

  const updateStatus = async (orderId, newStatus) => {
    try {
      setUpdatingId(orderId);

      await API.patch(`orders/admin/${orderId}/status/`, {
        status: newStatus,
      });

      await fetchOrders();
    } catch (err) {
      console.error(err.response?.data || err);
      setError("Unable to update order status.");
    } finally {
      setUpdatingId(null);
    }
  };

  if (loading) return <p>Loading orders...</p>;

  return (
    <div className="admin-orders-container">
      <h1>Admin Order Management</h1>
      <div className="admin-stats">

  <div className="stat-card">
    <h3>Total Orders</h3>
    <h2>{totalOrders}</h2>
  </div>

  <div className="stat-card">
    <h3>Pending Orders</h3>
    <h2>{pendingOrders}</h2>
  </div>

  <div className="stat-card">
    <h3>Shipped Orders</h3>
    <h2>{shippedOrders}</h2>
  </div>

  <div className="stat-card">
    <h3>Total Revenue</h3>
    <h2>₹{totalRevenue.toLocaleString("en-IN")}</h2>
  </div>
  </div>
<div className="analytics-grid">

  {/* Order Status Distribution */}
  <div className="status-chart">
    <h2>Order Status Distribution</h2>

    {statusCounts.map((item) => (
      <div className="status-bar-item" key={item.status}>
        <div className="status-bar-header">
          <span>{item.status}</span>
          <strong>{item.count}</strong>
        </div>

        <div className="status-bar-bg">
          <div
            className={`status-bar-fill ${item.status.toLowerCase()}`}
            style={{
              width: `${
                totalOrders
                  ? (item.count / totalOrders) * 100
                  : 0
              }%`,
            }}
          />
        </div>
      </div>
    ))}
  </div>

  {/* Monthly Sales Revenue */}
  <div className="sales-chart">
    <h2>Monthly Sales Revenue</h2>

    <ResponsiveContainer width="100%" height={300}>
      <BarChart data={monthlySales}>
        <CartesianGrid strokeDasharray="3 3" />
        <XAxis dataKey="month" />
        <YAxis />
        <Tooltip
          formatter={(value) => [
            `₹${Number(value).toLocaleString("en-IN")}`,
            "Revenue",
          ]}
        />
        <Bar
          dataKey="revenue"
          fill="#2563eb"
          radius={[8, 8, 0, 0]}
        />
      </BarChart>
    </ResponsiveContainer>
  </div>

</div>


      {error && <p className="checkout-error">{error}</p>}

      {orders.length === 0 ? (
        <p>No orders found.</p>
      ) : (
        orders.map((order) => (
          <div className="order-info" key={order.id}>
            <h2>Order #{order.id}</h2>
            <p>Customer: {order.full_name}</p>
            <p>Phone: {order.phone}</p>
            <p>Total: ₹{Number(order.total_amount).toFixed(2)}</p>
            <p>Payment: Cash on Delivery</p>

            <label>Update Status: </label>

            <select
              value={order.status}
              disabled={updatingId === order.id}
              onChange={(e) =>
                updateStatus(order.id, e.target.value)
              }
            >
              <option value="pending">Pending</option>
              <option value="confirmed">Confirmed</option>
              <option value="shipped">Shipped</option>
              <option value="delivered">Delivered</option>
              <option value="cancelled">Cancelled</option>
            </select>

            <h3>Products</h3>

            {order.items?.map((item) => (
              <p key={item.id}>
                {item.product_name} × {item.quantity}
              </p>
            ))}
          </div>
        ))
      )}
    </div>
  );
}

export default AdminOrders;
