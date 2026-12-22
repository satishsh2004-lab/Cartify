
function OrderTracker({ status }) {
  const steps = [
    "pending",
    "confirmed",
    "shipped",
    "delivered",
  ];

  const currentStep = steps.indexOf(status?.toLowerCase());

  if (status?.toLowerCase() === "cancelled") {
    return (
      <div className="order-cancelled">
        <span>✕</span>
        <strong>Order Cancelled</strong>
      </div>
    );
  }

  return (
    <div className="order-tracker">
      {steps.map((step, index) => (
        <div
          className={`tracker-step ${
            index <= currentStep ? "completed" : ""
          }`}
          key={step}
        >
          <div className="tracker-circle">
            {index < currentStep ? "✓" : index + 1}
          </div>

          <p>
            {step.charAt(0).toUpperCase() + step.slice(1)}
          </p>
        </div>
      ))}
    </div>
  );
}

export default OrderTracker;
