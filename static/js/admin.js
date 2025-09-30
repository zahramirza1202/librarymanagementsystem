// Run everything after DOM is ready
document.addEventListener("DOMContentLoaded", () => {
    loadBooks();
    setupAddBookForm();
    setupSearchBox();
  });
  
  // ---------------- Load All Books ----------------
  async function loadBooks() {
    const tbody = document.getElementById("booksTableBody");
    if (!tbody) return;
  
    try {
      const res = await fetch("/api/books");
      const books = await res.json();
      renderBooksTable(books, tbody);
    } catch (err) {
      console.error("Error loading books:", err);
      tbody.innerHTML = `<tr><td colspan="5" class="text-center text-danger">Failed to load books</td></tr>`;
    }
  }
  
  // ---------------- Render Books ----------------
  function renderBooksTable(books, tbody) {
    tbody.innerHTML = "";
    books.forEach(book => {
      tbody.innerHTML += `
        <tr>
          <td>${book.id}</td>
          <td><a href="/books/${book.id}">${book.title}</a></td>
          <td>${book.author}</td>
          <td>${book.available_copies}</td>
          <td>
            <button class="btn btn-sm btn-primary edit-btn" data-id="${book.id}">Edit</button>
            <button class="btn btn-sm btn-danger delete-btn" data-id="${book.id}">Delete</button>
          </td>
        </tr>`;
    });
  
    // re-hook buttons after render
    document.querySelectorAll(".edit-btn").forEach(btn => {
      btn.addEventListener("click", () => editBook(btn.dataset.id));
    });
    document.querySelectorAll(".delete-btn").forEach(btn => {
      btn.addEventListener("click", () => deleteBook(btn.dataset.id));
    });
  }
  
  // ---------------- Search Box ----------------
  function setupSearchBox() {
    const searchBox = document.getElementById("searchBox");
    const tbody = document.getElementById("booksTableBody");
  
    if (!searchBox || !tbody) return;
  
    searchBox.addEventListener("keyup", async () => {
      const q = searchBox.value.trim();
      try {
        const res = await fetch(`/api/books/search?q=${encodeURIComponent(q)}`);
        const books = await res.json();
        renderBooksTable(books, tbody);
      } catch (err) {
        console.error("Search error:", err);
      }
    });
  }
  
  // ---------------- Add Book Form ----------------
  function setupAddBookForm() {
    const form = document.getElementById("addBookForm");
    if (!form) return;
  
    form.addEventListener("submit", async e => {
      e.preventDefault();
  
      const title = document.getElementById("title").value.trim();
      const author = document.getElementById("author").value.trim();
      const copiesRaw = document.getElementById("copies").value.trim();
      const copies = parseInt(copiesRaw, 10);
  
      const token = localStorage.getItem("access_token");
  
      if (!token) {
        alert("You must be logged in as admin.");
        return;
      }
  
      if (!title || !author || isNaN(copies)) {
        alert("❌ Please provide valid title, author, and numeric copies.");
        return;
      }
  
      try {
        const res = await fetch("/api/books", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "Authorization": `Bearer ${token}`
          },
          body: JSON.stringify({
            title,
            author,
            available_copies: copies
          })
        });
  
        const data = await res.json();
        if (res.ok) {
          alert("✅ Book added successfully!");
          form.reset();
          loadBooks();
        } else {
          alert(`❌ Failed: ${data.msg || "Unknown error"}`);
        }
      } catch (err) {
        console.error("Add book error:", err);
        alert("❌ Failed to add book");
      }
    });
  }
  
  // ---------------- Edit Book ----------------
  async function editBook(id) {
    const title = prompt("Enter new title (leave blank to skip):");
    const author = prompt("Enter new author (leave blank to skip):");
    const copiesRaw = prompt("Enter available copies (leave blank to skip):");
  
    // Build payload only for valid fields
    const payload = {};
    if (title) payload.title = title;
    if (author) payload.author = author;
    if (copiesRaw) {
      const parsed = parseInt(copiesRaw, 10);
      if (!isNaN(parsed)) {
        payload.available_copies = parsed;
      } else {
        alert("❌ Copies must be a number.");
        return;
      }
    }
  
    if (Object.keys(payload).length === 0) {
      alert("No changes provided.");
      return;
    }
  
    const token = localStorage.getItem("access_token");
    if (!token) {
      alert("You must be logged in as admin.");
      return;
    }
  
    try {
      const res = await fetch(`/api/books/${id}`, {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
          "Authorization": `Bearer ${token}`
        },
        body: JSON.stringify(payload)
      });
  
      const data = await res.json();
      if (res.ok) {
        alert("✅ Book updated!");
        loadBooks();
      } else {
        alert(`❌ Failed: ${data.msg || "Unknown error"}`);
      }
    } catch (err) {
      console.error("Edit error:", err);
      alert("❌ Failed to edit book");
    }
  }
  
  // ---------------- Delete Book ----------------
  async function deleteBook(id) {
    if (!confirm("Are you sure you want to delete this book?")) return;
  
    const token = localStorage.getItem("access_token");
    if (!token) {
      alert("You must be logged in as admin.");
      return;
    }
  
    try {
      console.log("Token in delete:", token); // debug
      const res = await fetch(`/api/books/${id}`, {
        method: "DELETE",
        headers: { "Authorization": `Bearer ${token}` }
      });
  
      if (res.ok) {
        alert("✅ Book deleted!");
        loadBooks();
      } else {
        const data = await res.json();
        alert(`❌ Failed: ${data.msg || "Unknown error"}`);
      }
    } catch (err) {
      console.error("Delete error:", err);
      alert("❌ Failed to delete book");
    }
  }