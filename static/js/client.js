// client.js
// Handles live search & book catalog rendering for all users

document.addEventListener("DOMContentLoaded", () => {
  loadBooks();          // Load all books on page load
  setupSearchBox();     // Hook up search box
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
    tbody.innerHTML = `<tr><td colspan="4" class="text-center text-danger">Failed to load books</td></tr>`;
  }
}

// ---------------- Render Books Table ----------------
function renderBooksTable(books, tbody) {
  tbody.innerHTML = "";

  if (!books.length) {
    tbody.innerHTML = `<tr><td colspan="4" class="text-center text-muted">No books found</td></tr>`;
    return;
  }

  books.forEach(book => {
    tbody.innerHTML += `
      <tr>
        <td>${book.id}</td>
        <td><a href="/books/${book.id}">${book.title}</a></td>
        <td>${book.author}</td>
        <td>${book.available_copies}</td>
      </tr>`;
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