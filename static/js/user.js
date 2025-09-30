// user.js
// Handles borrowing and returning books for logged-in users

document.addEventListener("DOMContentLoaded", () => {
  setupBorrowButtons();    // For book detail pages
  setupReturnButtons();    // For "My Borrowed Books" page
});

// ---------------- Borrow Book ----------------
function setupBorrowButtons() {
  const borrowBtn = document.getElementById("borrowBtn");

  if (borrowBtn) {
    borrowBtn.addEventListener("click", async () => {
      const bookId = borrowBtn.dataset.bookId;
      const token = localStorage.getItem("access_token");

      if (!token) {
        alert("Please log in first!");
        return;
      }

      try {
        const res = await fetch(`/api/borrow/${bookId}`, {
          method: "POST",
          headers: {
            "Authorization": `Bearer ${token}`
          }
        });

        const data = await res.json();
        if (res.ok) {
          alert("✅ Book borrowed successfully!");
          location.reload();    // Refresh page to update available copies
        } else {
          alert(`❌ Failed: ${data.msg || "Unable to borrow book"}`);
        }
      } catch (err) {
        console.error("Borrow error:", err);
        alert("❌ Error borrowing book");
      }
    });
  }
}

// ---------------- Return Book ----------------


function setupReturnButtons() {
  document.querySelectorAll(".returnBtn").forEach(button => {
    button.addEventListener("click", async () => {
      const borrowId = button.dataset.borrowId;
      const token = localStorage.getItem("access_token");
      
      if (!token) {
        alert("You must be logged in.");
        return;
      }

      try {
        const res = await fetch(`/api/return/${borrowId}`, {
          method: "POST",
          headers: {
            "Authorization": `Bearer ${token}`,
            "Content-Type": "application/json"
          }
        });

        if (res.ok) {
          alert("Book returned successfully!");
          location.reload(); // refresh table
        } else {
          const data = await res.json();
          alert(`Error: ${data.message || "Could not return book"}`);
        }
      } catch (err) {
        console.error(err);
        alert("Network error");
      }
    });
  });
}