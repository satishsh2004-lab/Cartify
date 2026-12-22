
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import API from "../services/api";

// Load Razorpay Checkout script
const loadRazorpayScript = () => {
  return new Promise((resolve) => {
    if (window.Razorpay) {
      resolve(true);
      return;
    }

    const existingScript = document.querySelector(
      'script[src="https://checkout.razorpay.com/v1/checkout.js"]'
    );

    if (existingScript) {
      existingScript.addEventListener("load", () => resolve(true), {
        once: true,
      });
      existingScript.addEventListener("error", () => resolve(false), {
        once: true,
      });
      return;
    }

    const script = document.createElement("script");
    script.src = "https://checkout.razorpay.com/v1/checkout.js";
    script.async = true;

    script.onload = () => resolve(true);
    script.onerror = () => resolve(false);

    document.body.appendChild(script);
  });
};

function Checkout({ cart, onOrderSuccess }) {
  const navigate = useNavigate();

  const [formData, setFormData] = useState({
    full_name: "",
    phone: "",
    address: "",
    city: "",
    state: "",
    pincode: "",
  });

  const [paymentMethod, setPaymentMethod] = useState("cod");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [couponCode, setCouponCode] = useState("");
  const [appliedCoupon, setAppliedCoupon] = useState(null);
  const [couponLoading, setCouponLoading] = useState(false);
  const [couponMessage, setCouponMessage] = useState("");

  const totalAmount = cart.reduce(
    (total, item) => total + Number(item.price) * item.quantity,
    0
  );

  const discountAmount = appliedCoupon
    ? Number(appliedCoupon.discount)
    : 0;

  const finalAmount = Math.max(0, totalAmount - discountAmount);

  const getCartItems = () =>
    cart.map((item) => ({
      product_id: item.id,
      quantity: item.quantity,
    }));

  const handleApplyCoupon = async () => {
    if (!couponCode.trim()) {
      setCouponMessage("Please enter a coupon code.");
      return;
    }

    try {
      setCouponLoading(true);
      setCouponMessage("");

      const response = await API.post("orders/coupons/validate/", {
        code: couponCode.trim().toUpperCase(),
        items: getCartItems(),
      });

      setAppliedCoupon(response.data);
      setCouponMessage(response.data.message);
    } catch (err) {
      setAppliedCoupon(null);
      setCouponMessage(
        err.response?.data?.error || "Unable to apply coupon."
      );
    } finally {
      setCouponLoading(false);
    }
  };

  const handleRemoveCoupon = () => {
    setAppliedCoupon(null);
    setCouponCode("");
    setCouponMessage("Coupon removed.");
  };

  const handleChange = (e) => {
    const { name, value } = e.target;

    setFormData((prev) => ({
      ...prev,
      [name]: value,
    }));
  };

  const completeOrder = (order) => {
    if (!order?.id) {
      throw new Error("Order details were not received.");
    }

    onOrderSuccess();

    navigate(`/order-success/${order.id}`, {
      state: { order },
    });
  };

  // Cash on Delivery
  const handleCODPayment = async () => {
    const response = await API.post("orders/place/", {
      ...formData,
      payment_method: "cod",
      items: getCartItems(),
      coupon_code: appliedCoupon?.code || "",
    });

    completeOrder(response.data.order);
  };

  // Razorpay payment
  const handleRazorpayPayment = async () => {
    const scriptLoaded = await loadRazorpayScript();

    if (!scriptLoaded || !window.Razorpay) {
      throw new Error(
        "Unable to load Razorpay. Please check your internet connection."
      );
    }

    const response = await API.post("orders/payment/create/", {
      ...formData,
      items: getCartItems(),
      coupon_code: appliedCoupon?.code || "",
    });

    const paymentData = response.data;

    if (
      !paymentData.razorpay_order_id ||
      !paymentData.razorpay_key_id
    ) {
      throw new Error("Razorpay order details are missing.");
    }

    const options = {
      key: paymentData.razorpay_key_id,
      amount: paymentData.amount,
      currency: paymentData.currency,
      name: "Cartify",
      description: "Cartify Order Payment",
      order_id: paymentData.razorpay_order_id,

      prefill: {
        name: formData.full_name,
        contact: formData.phone,
      },

      notes: {
        cartify_order_id: paymentData.order_id.toString(),
      },

      theme: {
        color: "#2563eb",
      },

      handler: async (paymentResponse) => {
        try {
          setLoading(true);
          setError("");

          const verificationResponse = await API.post(
            "orders/payment/verify/",
            {
              razorpay_order_id: paymentResponse.razorpay_order_id,
              razorpay_payment_id: paymentResponse.razorpay_payment_id,
              razorpay_signature: paymentResponse.razorpay_signature,
            }
          );

          completeOrder(verificationResponse.data.order);
        } catch (err) {
          console.error("Payment verification error:", err);

          setError(
            err.response?.data?.error ||
              err.message ||
              "Payment verification failed. Please contact support if money was deducted."
          );
        } finally {
          setLoading(false);
        }
      },

      modal: {
        ondismiss: () => {
          setLoading(false);
          setError(
            "Payment window closed. Your payment has not been confirmed."
          );
        },
      },
    };

    const razorpay = new window.Razorpay(options);

    razorpay.on("payment.failed", (response) => {
      console.error("Razorpay payment failed:", response.error);

      setLoading(false);
      setError(
        response.error?.description || "Payment failed. Please try again."
      );
    });

    razorpay.open();
  };

  const handleSubmit = async (e) => {
    e.preventDefault();

    if (loading) return;

    setError("");

    if (cart.length === 0) {
      setError("Your cart is empty.");
      return;
    }

    try {
      setLoading(true);

      if (paymentMethod === "cod") {
        await handleCODPayment();
      } else {
        await handleRazorpayPayment();
      }
    } catch (err) {
      console.error("Checkout error:", err);

      setError(
        err.response?.data?.error ||
          err.message ||
          "Unable to process your order. Please try again."
      );

      setLoading(false);
    }
  };

  return (
    <div className="checkout-container">
      <h2>Checkout</h2>

      <form onSubmit={handleSubmit}>
        <input
          name="full_name"
          placeholder="Full Name"
          value={formData.full_name}
          onChange={handleChange}
          required
        />

        <input
          name="phone"
          type="tel"
          placeholder="Phone Number"
          value={formData.phone}
          onChange={handleChange}
          required
        />

        <textarea
          name="address"
          placeholder="Delivery Address"
          value={formData.address}
          onChange={handleChange}
          required
        />

        <input
          name="city"
          placeholder="City"
          value={formData.city}
          onChange={handleChange}
          required
        />

        <input
          name="state"
          placeholder="State"
          value={formData.state}
          onChange={handleChange}
          required
        />

        <input
          name="pincode"
          placeholder="PIN Code"
          value={formData.pincode}
          onChange={handleChange}
          required
        />

        <div className="coupon-section">
          <h3>Have a Coupon?</h3>

          <div className="coupon-input-group">
            <input
              type="text"
              placeholder="Enter coupon code"
              value={couponCode}
              onChange={(e) =>
                setCouponCode(e.target.value.toUpperCase())
              }
              disabled={!!appliedCoupon || couponLoading}
            />

            {!appliedCoupon ? (
              <button
                type="button"
                onClick={handleApplyCoupon}
                disabled={couponLoading || !couponCode.trim()}
              >
                {couponLoading ? "Applying..." : "Apply"}
              </button>
            ) : (
              <button
                type="button"
                onClick={handleRemoveCoupon}
                disabled={couponLoading}
              >
                Remove
              </button>
            )}
          </div>

          {couponMessage && (
            <p
              className={
                appliedCoupon ? "coupon-success" : "checkout-error"
              }
            >
              {couponMessage}
            </p>
          )}
        </div>

        <h3>Payment Method</h3>

        <div className="payment-options">
          <label
            className={`payment-option ${
              paymentMethod === "cod" ? "selected" : ""
            }`}
          >
            <input
              type="radio"
              name="payment_method"
              value="cod"
              checked={paymentMethod === "cod"}
              onChange={(e) => setPaymentMethod(e.target.value)}
            />

            <span>Cash on Delivery (COD)</span>
          </label>

          <label
            className={`payment-option ${
              paymentMethod === "razorpay" ? "selected" : ""
            }`}
          >
            <input
              type="radio"
              name="payment_method"
              value="razorpay"
              checked={paymentMethod === "razorpay"}
              onChange={(e) => setPaymentMethod(e.target.value)}
            />

            <div>
              <strong>Pay Online with Razorpay</strong>
              <p>UPI, Credit Card, Debit Card and Net Banking</p>
              <small>Secure Test Mode Payment</small>
            </div>
          </label>
        </div>

        <div className="checkout-total">
          <div>
            <span>Subtotal:</span>
            <strong>
              ₹
              {totalAmount.toLocaleString("en-IN", {
                minimumFractionDigits: 2,
                maximumFractionDigits: 2,
              })}
            </strong>
          </div>

          {appliedCoupon && (
            <div>
              <span>Discount ({appliedCoupon.code}):</span>
              <strong className="coupon-success">
                - ₹
                {discountAmount.toLocaleString("en-IN", {
                  minimumFractionDigits: 2,
                  maximumFractionDigits: 2,
                })}
              </strong>
            </div>
          )}

          <div>
            <strong>Final Amount:</strong>
            <strong>
              ₹
              {finalAmount.toLocaleString("en-IN", {
                minimumFractionDigits: 2,
                maximumFractionDigits: 2,
              })}
            </strong>
          </div>
        </div>

        <button
          type="submit"
          disabled={loading || cart.length === 0}
        >
          {loading
            ? "Processing..."
            : paymentMethod === "razorpay"
              ? "Pay Now"
              : "Place Order"}
        </button>

        {error && (
          <p className="checkout-error" role="alert">
            {error}
          </p>
        )}
      </form>
    </div>
  );
}

export default Checkout;
