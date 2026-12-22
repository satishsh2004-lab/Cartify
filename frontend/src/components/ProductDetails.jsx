
import { useEffect, useState } from "react";
import { useParams, useNavigate, Link } from "react-router-dom";
import API from "../services/api";

function getErrorMessage(error) {
  const data = error?.response?.data;

  if (!data) {
    return "Something went wrong. Please try again.";
  }

  if (typeof data === "string") {
    return data;
  }

  if (data.detail) {
    return data.detail;
  }

  if (data.non_field_errors) {
    return data.non_field_errors.join(" ");
  }

  const firstError = Object.values(data)[0];

  if (Array.isArray(firstError)) {
    return firstError.join(" ");
  }

  if (typeof firstError === "string") {
    return firstError;
  }

  return "Unable to complete your request. Please try again.";
}

function ProductDetails({ onAddToCart }) {
  const { id } = useParams();
  const navigate = useNavigate();

  const [product, setProduct] = useState(null);
  const [quantity, setQuantity] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [added, setAdded] = useState(false);

  const [reviews, setReviews] = useState([]);
  const [reviewsLoading, setReviewsLoading] = useState(true);
  const [reviewError, setReviewError] = useState("");

  const [rating, setRating] = useState(5);
  const [comment, setComment] = useState("");
  const [editingReview, setEditingReview] = useState(null);
  const [submittingReview, setSubmittingReview] = useState(false);

  const isLoggedIn = Boolean(sessionStorage.getItem("access"));

  useEffect(() => {
    let active = true;

    setLoading(true);
    setError("");

    API.get(`products/${id}/`)
      .then((response) => {
        if (active) {
          setProduct(response.data);
          setLoading(false);
        }
      })
      .catch((err) => {
        console.error("Product loading error:", err);

        if (active) {
          setError("Product not found.");
          setLoading(false);
        }
      });

    return () => {
      active = false;
    };
  }, [id]);

  const loadReviews = async () => {
    setReviewsLoading(true);
    setReviewError("");

    try {
      const response = await API.get("reviews/", {
        params: { product_id: id }
      });

      const data = response.data;
      setReviews(Array.isArray(data) ? data : data.results || []);
    } catch (err) {
      console.error("Review loading error:", err);
      setReviewError("Unable to load reviews. Please refresh the page.");
    } finally {
      setReviewsLoading(false);
    }
  };

  useEffect(() => {
    loadReviews();
  }, [id]);

  const handleAddToCart = () => {
    if (!product || product.stock <= 0 || !product.is_available) {
      return;
    }

    onAddToCart(product, quantity);
    setAdded(true);

    setTimeout(() => {
      setAdded(false);
    }, 1200);
  };

  const handleReviewSubmit = async (event) => {
    event.preventDefault();

    if (!isLoggedIn) {
      navigate("/login");
      return;
    }

    if (!comment.trim()) {
      setReviewError("Please write a comment before submitting.");
      return;
    }

    setSubmittingReview(true);
    setReviewError("");

    try {
      if (editingReview) {
        await API.patch(`reviews/${editingReview.id}/`, {
          rating,
          comment: comment.trim()
        });
      } else {
        await API.post("reviews/", {
          product_id: Number(id),
          rating,
          comment: comment.trim()
        });
      }

      setRating(5);
      setComment("");
      setEditingReview(null);

      await loadReviews();
    } catch (err) {
      setReviewError(getErrorMessage(err));
    } finally {
      setSubmittingReview(false);
    }
  };

  const handleEditReview = (review) => {
    setEditingReview(review);
    setRating(review.rating);
    setComment(review.comment);
    setReviewError("");

    document.getElementById("review-form")?.scrollIntoView({
      behavior: "smooth",
      block: "center"
    });
  };

  const handleDeleteReview = async (reviewId) => {
    const confirmed = window.confirm(
      "Are you sure you want to delete your review?"
    );

    if (!confirmed) return;

    try {
      await API.delete(`reviews/${reviewId}/`);
      await loadReviews();

      if (editingReview?.id === reviewId) {
        setEditingReview(null);
        setRating(5);
        setComment("");
      }
    } catch (err) {
      setReviewError(getErrorMessage(err));
    }
  };

  const cancelEditing = () => {
    setEditingReview(null);
    setRating(5);
    setComment("");
    setReviewError("");
  };

  if (loading) return <p>Loading product...</p>;
  if (error) return <p>{error}</p>;
  if (!product) return <p>Product not found.</p>;

  const imageUrl = product.image_url || (
    product.image
      ? product.image.startsWith("http")
        ? product.image
        : `http://127.0.0.1:8000${product.image}`
      : null
  );

  const averageRating =
    reviews.length > 0
      ? reviews.reduce((total, review) => total + Number(review.rating), 0) /
        reviews.length
      : Number(product.average_rating || 0);

  const reviewCount =
    reviews.length > 0
      ? reviews.length
      : Number(product.review_count || 0);

  const myReview = reviews.find((review) => review.is_owner);

  return (
    <div className="product-details-page">

      <div className="product-details">
        <div className="product-details-image">
          {imageUrl ? (
            <img src={imageUrl} alt={product.name} />
          ) : (
            <div className="no-image">No image available</div>
          )}
        </div>

        <div className="product-details-info">
          <h1>{product.name}</h1>

          <h2>
            ₹{Number(product.price).toLocaleString("en-IN")}
          </h2>

          <div className="product-rating-summary">
            {reviewCount > 0 ? (
              <>
                <span className="review-stars">
                  {"★".repeat(Math.round(averageRating))}
                  {"☆".repeat(5 - Math.round(averageRating))}
                </span>
                <strong>{averageRating.toFixed(1)}</strong>
                <span>({reviewCount} reviews)</span>
              </>
            ) : (
              <span>No reviews yet</span>
            )}
          </div>

          <p>{product.description}</p>

          <p>
            <strong>Available Stock:</strong> {product.stock}
          </p>

          <div className="quantity-selector">
            <button
              type="button"
              onClick={() => setQuantity((q) => Math.max(1, q - 1))}
              disabled={quantity <= 1}
            >
              -
            </button>

            <span>{quantity}</span>

            <button
              type="button"
              onClick={() =>
                setQuantity((q) => Math.min(Number(product.stock), q + 1))
              }
              disabled={quantity >= Number(product.stock)}
            >
              +
            </button>
          </div>

          <button
            type="button"
            className={`checkout-button ${added ? "added-animation" : ""}`}
            onClick={handleAddToCart}
            disabled={product.stock <= 0 || !product.is_available}
          >
            {added ? "✓ Added to Cart" : "Add to Cart"}
          </button>

          <button
            type="button"
            onClick={() => navigate("/")}
          >
            Back to Shopping
          </button>
        </div>
      </div>

      {/* CUSTOMER REVIEWS */}
      <section className="review-section">
        <h2>Customer Reviews</h2>

        <div className="review-overview">
          <div className="review-overview-rating">
            <strong>
              {reviewCount > 0 ? averageRating.toFixed(1) : "—"}
            </strong>
            <span className="review-stars">
              {"★".repeat(Math.round(averageRating))}
              {"☆".repeat(5 - Math.round(averageRating))}
            </span>
            <span>{reviewCount} reviews</span>
          </div>
        </div>

        {/* REVIEW FORM */}
        <div className="review-form" id="review-form">
          <h3>
            {editingReview ? "Edit Your Review" : "Write a Review"}
          </h3>

          {!isLoggedIn ? (
            <p>
              Please <Link to="/login">log in</Link> to write a review.
            </p>
          ) : myReview && !editingReview ? (
            <p>You have already reviewed this product. You can edit your review below.</p>
          ) : (
            <form onSubmit={handleReviewSubmit}>
              <label>Choose your rating</label>

              <div className="star-rating-input">
                {[1, 2, 3, 4, 5].map((star) => (
                  <button
                    key={star}
                    type="button"
                    className={star <= rating ? "selected" : ""}
                    onClick={() => setRating(star)}
                    aria-label={`${star} star${star > 1 ? "s" : ""}`}
                  >
                    ★
                  </button>
                ))}
              </div>

              <label htmlFor="review-comment">Your comment</label>

              <textarea
                id="review-comment"
                value={comment}
                onChange={(event) => setComment(event.target.value)}
                placeholder="Share your experience with this product..."
                rows="4"
                required
              />

              {reviewError && (
                <p className="review-error">{reviewError}</p>
              )}

              <div className="review-form-actions">
                <button
                  type="submit"
                  className="review-submit-button"
                  disabled={submittingReview}
                >
                  {submittingReview
                    ? "Please wait..."
                    : editingReview
                      ? "Update Review"
                      : "Submit Review"}
                </button>

                {editingReview && (
                  <button
                    type="button"
                    className="review-cancel-button"
                    onClick={cancelEditing}
                  >
                    Cancel
                  </button>
                )}
              </div>
            </form>
          )}

          {reviewError && !isLoggedIn && (
            <p className="review-error">{reviewError}</p>
          )}
        </div>

        {/* REVIEW LIST */}
        <div className="review-list">
          <h3>What Customers Say</h3>

          {reviewsLoading ? (
            <p>Loading reviews...</p>
          ) : reviewError && reviews.length === 0 ? (
            <p className="review-error">{reviewError}</p>
          ) : reviews.length === 0 ? (
            <p>No reviews yet. Be the first to review this product after delivery!</p>
          ) : (
            reviews.map((review) => (
              <article className="review-card" key={review.id}>
                <div className="review-card-header">
                  <div>
                    <strong>{review.username}</strong>

                    {review.verified_purchase && (
                      <span className="verified-purchase">
                        ✓ Verified Purchase
                      </span>
                    )}
                  </div>

                  <span className="review-date">
                    {new Date(review.created_at).toLocaleDateString("en-IN")}
                  </span>
                </div>

                <div className="review-stars">
                  {"★".repeat(review.rating)}
                  {"☆".repeat(5 - review.rating)}
                </div>

                <p>{review.comment}</p>

                {review.is_owner && (
                  <div className="review-actions">
                    <button
                      type="button"
                      onClick={() => handleEditReview(review)}
                    >
                      Edit
                    </button>

                    <button
                      type="button"
                      onClick={() => handleDeleteReview(review.id)}
                    >
                      Delete
                    </button>
                  </div>
                )}
              </article>
            ))
          )}
        </div>
      </section>
    </div>
  );
}

export default ProductDetails;
