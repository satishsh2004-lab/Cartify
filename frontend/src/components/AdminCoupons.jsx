
import { useEffect, useState } from "react";
import API from "../services/api";

const initialForm = {
  code: "",
  discount_type: "percentage",
  discount_value: "",
  min_order_amount: "0",
  max_discount: "",
  valid_from: "",
  valid_until: "",
  usage_limit: "",
  is_active: true,
};

function AdminCoupons() {
  const [coupons, setCoupons] = useState([]);
  const [form, setForm] = useState(initialForm);
  const [editingId, setEditingId] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  const fetchCoupons = async () => {
    try {
      const response = await API.get("orders/admin/coupons/");
      setCoupons(response.data);
      setError("");
    } catch (err) {
      console.error(err.response?.data || err);
      setError("Unable to load coupons. Check admin permissions.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchCoupons();
  }, []);

  const handleChange = (e) => {
    const { name, value, type, checked } = e.target;

    setForm((previous) => ({
      ...previous,
      [name]: type === "checkbox" ? checked : value,
    }));
  };

  const resetForm = () => {
    setForm(initialForm);
    setEditingId(null);
    setError("");
  };

  const handleSubmit = async (e) => {
    e.preventDefault();

    setSaving(true);
    setError("");
    setMessage("");

    try {
      const payload = {
        ...form,
        code: form.code.trim().toUpperCase(),
        discount_value: form.discount_value,
        min_order_amount: form.min_order_amount || "0",
        max_discount: form.max_discount || null,
        usage_limit: form.usage_limit || null,
      };

      if (editingId) {
        await API.patch(
          `orders/admin/coupons/${editingId}/`,
          payload
        );
        setMessage("Coupon updated successfully!");
      } else {
        await API.post("orders/admin/coupons/", payload);
        setMessage("Coupon created successfully!");
      }

      resetForm();
      await fetchCoupons();
    } catch (err) {
      console.error(err.response?.data || err);

      const data = err.response?.data;
      setError(
        typeof data === "object"
          ? JSON.stringify(data)
          : "Unable to save coupon."
      );
    } finally {
      setSaving(false);
    }
  };

  const editCoupon = (coupon) => {
    const toLocalDateTime = (value) => {
      const date = new Date(value);
      const offset = date.getTimezoneOffset() * 60000;
      return new Date(date.getTime() - offset)
        .toISOString()
        .slice(0, 16);
    };

    setForm({
      code: coupon.code,
      discount_type: coupon.discount_type,
      discount_value: coupon.discount_value,
      min_order_amount: coupon.min_order_amount,
      max_discount: coupon.max_discount ?? "",
      valid_from: toLocalDateTime(coupon.valid_from),
      valid_until: toLocalDateTime(coupon.valid_until),
      usage_limit: coupon.usage_limit ?? "",
      is_active: coupon.is_active,
    });

    setEditingId(coupon.id);
    setError("");
    setMessage("");
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const deleteCoupon = async (id) => {
    if (!window.confirm("Are you sure you want to delete this coupon?")) {
      return;
    }

    try {
      await API.delete(`orders/admin/coupons/${id}/`);
      setMessage("Coupon deleted successfully!");
      await fetchCoupons();
    } catch (err) {
      console.error(err.response?.data || err);
      setError("Unable to delete coupon.");
    }
  };

  const toggleCoupon = async (coupon) => {
    try {
      await API.patch(`orders/admin/coupons/${coupon.id}/`, {
        is_active: !coupon.is_active,
      });

      setMessage("Coupon status updated!");
      await fetchCoupons();
    } catch (err) {
      console.error(err.response?.data || err);
      setError("Unable to update coupon status.");
    }
  };

  if (loading) {
    return <p>Loading coupons...</p>;
  }

  return (
    <div className="admin-coupons-container">
      <h1>Coupon Management</h1>
      <p>Create and manage Cartify discount coupons.</p>

      {error && <p className="checkout-error">{error}</p>}
      {message && <p className="coupon-success">{message}</p>}

      <form className="admin-coupon-form" onSubmit={handleSubmit}>
        <h2>{editingId ? "Edit Coupon" : "Create New Coupon"}</h2>

        <label>Coupon Code</label>
        <input
          name="code"
          value={form.code}
          onChange={handleChange}
          placeholder="Example: SAVE20"
          maxLength={30}
          required
        />

        <label>Discount Type</label>
        <select
          name="discount_type"
          value={form.discount_type}
          onChange={handleChange}
        >
          <option value="percentage">Percentage (%)</option>
          <option value="fixed">Fixed Amount (₹)</option>
        </select>

        <label>Discount Value</label>
        <input
          type="number"
          name="discount_value"
          value={form.discount_value}
          onChange={handleChange}
          min="0.01"
          step="0.01"
          required
        />

        <label>Minimum Order Amount (₹)</label>
        <input
          type="number"
          name="min_order_amount"
          value={form.min_order_amount}
          onChange={handleChange}
          min="0"
          step="0.01"
        />

        <label>Maximum Discount (₹)</label>
        <input
          type="number"
          name="max_discount"
          value={form.max_discount}
          onChange={handleChange}
          min="0.01"
          step="0.01"
          placeholder="Optional"
        />

        <label>Valid From</label>
        <input
          type="datetime-local"
          name="valid_from"
          value={form.valid_from}
          onChange={handleChange}
          required
        />

        <label>Valid Until</label>
        <input
          type="datetime-local"
          name="valid_until"
          value={form.valid_until}
          onChange={handleChange}
          required
        />

        <label>Usage Limit</label>
        <input
          type="number"
          name="usage_limit"
          value={form.usage_limit}
          onChange={handleChange}
          min="1"
          placeholder="Unlimited if empty"
        />

        <label className="coupon-checkbox">
          <input
            type="checkbox"
            name="is_active"
            checked={form.is_active}
            onChange={handleChange}
          />
          Active Coupon
        </label>

        <div className="coupon-form-actions">
          <button type="submit" disabled={saving}>
            {saving
              ? "Saving..."
              : editingId
              ? "Update Coupon"
              : "Create Coupon"}
          </button>

          {editingId && (
            <button type="button" onClick={resetForm}>
              Cancel Edit
            </button>
          )}
        </div>
      </form>

      <h2>Existing Coupons ({coupons.length})</h2>

      {coupons.length === 0 ? (
        <p>No coupons available.</p>
      ) : (
        <div className="admin-coupon-list">
          {coupons.map((coupon) => (
            <div className="admin-coupon-card" key={coupon.id}>
              <h3>{coupon.code}</h3>

              <p>
                Discount: {coupon.discount_value}
                {coupon.discount_type === "percentage" ? "%" : " ₹"}
              </p>

              <p>Minimum Order: ₹{coupon.min_order_amount}</p>

              <p>
                Maximum Discount:{" "}
                {coupon.max_discount
                  ? `₹${coupon.max_discount}`
                  : "No limit"}
              </p>

              <p>
                Usage: {coupon.used_count} /{" "}
                {coupon.usage_limit ?? "Unlimited"}
              </p>

              <p>
                Valid Until:{" "}
                {new Date(coupon.valid_until).toLocaleString("en-IN")}
              </p>

              <p>
                Status: {coupon.is_active ? "Active" : "Inactive"}
              </p>

              <div className="coupon-card-actions">
                <button onClick={() => editCoupon(coupon)}>
                  Edit
                </button>

                <button onClick={() => toggleCoupon(coupon)}>
                  {coupon.is_active ? "Deactivate" : "Activate"}
                </button>

                <button onClick={() => deleteCoupon(coupon.id)}>
                  Delete
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export default AdminCoupons;
