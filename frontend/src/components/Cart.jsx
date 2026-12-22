import { useNavigate } from "react-router-dom";

function Cart({ cart, onUpdateQuantity, onRemove, onClose }) {
  const navigate = useNavigate();

  const total = cart.reduce(
    (sum, item) => sum + Number(item.price) * item.quantity,
    0
  );

  const handleCheckout = () => {
    if (cart.length === 0) return;

    onClose();
    navigate("/checkout");
  };

  return (
    <div className="cart-panel">
      <div className="cart-header">
        <h2>Shopping Cart</h2>
        <button type="button" onClick={onClose} aria-label="Close cart">
          ✕
        </button>
      </div>

      {cart.length === 0 ? (
        <p>Your cart is empty.</p>
      ) : (
        cart.map((item) => (
          <div className="cart-item" key={item.id}>
            <div>
              <h3>{item.name}</h3>
              <p>₹{Number(item.price).toLocaleString("en-IN")}</p>

              <div className="quantity-controls">
                <button
                  type="button"
                  onClick={() =>
                    onUpdateQuantity(item.id, item.quantity - 1)
                  }
                  disabled={item.quantity <= 1}
                  aria-label={`Decrease quantity of ${item.name}`}
                >
                  -
                </button>

                <span>{item.quantity}</span>

                <button
                  type="button"
                  onClick={() =>
                    onUpdateQuantity(item.id, item.quantity + 1)
                  }
                  disabled={item.quantity >= item.stock}
                  aria-label={`Increase quantity of ${item.name}`}
                >
                  +
                </button>
              </div>
            </div>

            <button
              type="button"
              onClick={() => onRemove(item.id)}
              aria-label={`Remove ${item.name} from cart`}
            >
              Remove
            </button>
          </div>
        ))
      )}

      <div className="cart-total">
        <h3>Total: ₹{total.toLocaleString("en-IN", {
          minimumFractionDigits: 2,
          maximumFractionDigits: 2,
        })}</h3>
      </div>

      <button
        type="button"
        className="checkout-button"
        onClick={handleCheckout}
        disabled={cart.length === 0}
      >
        Proceed to Checkout
      </button>
    </div>
  );
}

export default Cart;