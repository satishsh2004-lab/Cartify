
import { useEffect, useState } from "react";
import { useParams, useLocation, Link } from "react-router-dom";
import API from "../services/api";

function OrderSuccess() {
  const { id } = useParams();
  const location = useLocation();

  const [order, setOrder] = useState(
    location.state?.order || null
  );

  const [loading, setLoading] = useState(!location.state?.order);
  const [error, setError] = useState("");
  const [invoiceLoading, setInvoiceLoading] = useState(false);
  const [invoiceError, setInvoiceError] = useState("");

  useEffect(() => {
    if (location.state?.order) {
      setOrder(location.state.order);
      setLoading(false);
      return;
    }

    API.get(`orders/${id}/`)
      .then((response) => {
        setOrder(response.data);
        setLoading(false);
      })
      .catch((err) => {
        console.error(
          "ORDER DETAILS ERROR:",
          err.response?.data || err
        );

        setError("Unable to load order details. Please try again.");
        setLoading(false);
      });
  }, [id, location.state]);

  // Download PDF invoice
  const handleDownloadInvoice = async () => {
    try {
      setInvoiceLoading(true);
      setInvoiceError("");

      const response = await API.get(
        `orders/${id || order.id}/invoice/`,
        {
          responseType: "blob",
        }
      );

      const pdfBlob = new Blob(
        [response.data],
        { type: "application/pdf" }
      );

      const downloadUrl = window.URL.createObjectURL(pdfBlob);

      const link = document.createElement("a");
      link.href = downloadUrl;
      link.download = `Cartify_Invoice_${order.id}.pdf`;

      document.body.appendChild(link);
      link.click();
      link.remove();

      window.URL.revokeObjectURL(downloadUrl);

    } catch (err) {
      console.error(
        "INVOICE DOWNLOAD ERROR:",
        err.response?.data || err
      );

      setInvoiceError(
        "Unable to download invoice. Please try again."
      );
    } finally {
      setInvoiceLoading(false);
    }
  };

  if (loading) return <p>Loading order details...</p>;
  if (error) return <p>{error}</p>;
  if (!order) return <p>Order details not found.</p>;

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
    <div className="order-success-container">

      <div className="success-icon">✓</div>

      <h1>Order Placed Successfully!</h1>

      <p>Thank you for shopping with Cartify.</p>

      {/* Order Information */}
      <div className="order-info">

        <h2>Order #{order.id}</h2>

        <p>
          <strong>Status:</strong>{" "}
          {order.status}
        </p>

        <p>
          <strong>Payment Method:</strong>{" "}
          {paymentMethod}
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
          <strong>Total Amount:</strong>{" "}
          ₹{Number(order.total_amount).toFixed(2)}
        </p>

      </div>

      {/* Delivery Details */}
      <div className="order-info">

        <h3>Delivery Details</h3>

        <p>{order.full_name}</p>
        <p>{order.phone}</p>

        <p>
          {order.address}, {order.city}, {order.state} - {order.pincode}
        </p>

      </div>

      {/* Ordered Products */}
      <div className="order-info">

        <h3>Ordered Products</h3>

        {order.items?.map((item) => (
          <div className="order-item" key={item.id}>

            <span>
              {item.product_name} × {item.quantity}
            </span>

            <span>
              ₹{(
                Number(item.price) * item.quantity
              ).toFixed(2)}
            </span>

          </div>
        ))}

      </div>

      {/* Download Invoice */}
      <button
        type="button"
        className="download-invoice-btn"
        onClick={handleDownloadInvoice}
        disabled={invoiceLoading}
      >
        {invoiceLoading
          ? "Generating Invoice..."
          : "📄 Download PDF Invoice"}
      </button>

      {invoiceError && (
        <p className="invoice-error">
          {invoiceError}
        </p>
      )}

      <Link to="/" className="continue-shopping-btn">
        Continue Shopping
      </Link>

    </div>
  );
}

export default OrderSuccess;
