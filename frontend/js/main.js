const productGrid = document.querySelector("#product-grid");
const catalogStatus = document.querySelector("#catalog-status");
const searchInput = document.querySelector("#search");
const cartPanel = document.querySelector("#cart-panel");
const cartItemsElement = document.querySelector("#cart-items");
const cartCountElement = document.querySelector("#cart-count");
const cartTotalElement = document.querySelector("#cart-total");
const checkoutButton = document.querySelector("#checkout-button");
const checkoutDialog = document.querySelector("#checkout-dialog");
const checkoutForm = document.querySelector("#checkout-form");
const formError = document.querySelector("#form-error");
const submitOrderButton = document.querySelector("#submit-order");
const toast = document.querySelector("#toast");
const apiBaseUrl = window.FLOWER_SHOP_API_URL || "";
const assetBasePath = window.FLOWER_SHOP_ASSET_BASE || "/";

const products = [];
const cart = new Map();
let activeCategory = "all";
let toastTimeout;

function formatPrice(price) {
  return `${new Intl.NumberFormat("en-US").format(price)} د.ع`;
}

function assetUrl(path) {
  return `${assetBasePath}${path.replace(/^\/+/, "")}`;
}

function showToast(message) {
  toast.textContent = message;
  toast.classList.add("visible");
  clearTimeout(toastTimeout);
  toastTimeout = setTimeout(() => toast.classList.remove("visible"), 3600);
}

function makeElement(tag, className, text) {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (text !== undefined) element.textContent = text;
  return element;
}

function renderProducts() {
  const query = searchInput.value.trim().toLocaleLowerCase();
  const visibleProducts = products.filter((product) => {
    const matchesCategory = activeCategory === "all" || product.category === activeCategory;
    return matchesCategory && product.name.toLocaleLowerCase().includes(query);
  });

  productGrid.replaceChildren();
  if (!visibleProducts.length) {
    catalogStatus.textContent = "هیچ گوڵێک بەم گەڕانە نەدۆزرایەوە.";
    return;
  }

  catalogStatus.textContent = "";
  for (const product of visibleProducts) {
    const card = makeElement("article", "product-card");
    const imageWrap = makeElement("div", "product-image-wrap");
    const image = document.createElement("img");
    image.className = "product-image";
    image.src = assetUrl(product.image);
    image.alt = product.name;
    image.loading = "lazy";
    const category = makeElement(
      "span",
      "product-category",
      product.category === "natural" ? "سروشتی" : "دەستکرد",
    );
    imageWrap.append(image, category);

    const info = makeElement("div", "product-info");
    const name = makeElement("h3", "", product.name);
    const bottom = makeElement("div", "product-bottom");
    const price = makeElement("span", "product-price", formatPrice(product.price_iqd));
    const addButton = makeElement("button", "add-button", "زیادکردن بۆ سەبەتە");
    addButton.type = "button";
    addButton.addEventListener("click", () => addToCart(product.id));
    bottom.append(price, addButton);
    info.append(name, bottom);
    card.append(imageWrap, info);
    productGrid.append(card);
  }
}

function addToCart(productId) {
  const quantity = cart.get(productId) || 0;
  if (quantity >= 20) {
    showToast("بۆ هەر گوڵێک زۆرترین ژمارە ٢٠ دانەیە.");
    return;
  }
  cart.set(productId, quantity + 1);
  saveCart();
  renderCart();
  showToast("گوڵەکە زیادکرا بۆ سەبەتە.");
}

function saveCart() {
  try {
    localStorage.setItem("flower-shop-cart", JSON.stringify([...cart]));
  } catch (error) {
    console.error("Unable to save the shopping cart:", error);
    showToast("سەبەتە لەم ئامێرەدا پاشەکەوت نەکرا.");
  }
}

function restoreCart() {
  try {
    const savedCart = JSON.parse(localStorage.getItem("flower-shop-cart") || "[]");
    if (!Array.isArray(savedCart)) return;
    for (const entry of savedCart) {
      if (
        Array.isArray(entry) &&
        typeof entry[0] === "string" &&
        Number.isInteger(entry[1]) &&
        entry[1] >= 1 &&
        entry[1] <= 20
      ) {
        cart.set(entry[0], entry[1]);
      }
    }
  } catch (error) {
    console.error("Unable to restore the shopping cart:", error);
    showToast("نەتوانرا سەبەتەی پێشووتر بخوێندرێتەوە.");
  }
}

function changeQuantity(productId, adjustment) {
  const quantity = (cart.get(productId) || 0) + adjustment;
  if (quantity < 1) cart.delete(productId);
  else if (quantity <= 20) cart.set(productId, quantity);
  else {
    showToast("بۆ هەر گوڵێک زۆرترین ژمارە ٢٠ دانەیە.");
    return;
  }
  saveCart();
  renderCart();
}

function renderCart() {
  cartItemsElement.replaceChildren();
  let count = 0;
  let total = 0;
  const selectedProducts = [...cart.entries()]
    .map(([id, quantity]) => ({ product: products.find((item) => item.id === id), quantity }))
    .filter((entry) => entry.product);

  if (!selectedProducts.length) {
    cartItemsElement.append(makeElement("p", "cart-empty", "هێشتا هیچ گوڵێکت هەڵنەبژاردووە."));
  }

  for (const { product, quantity } of selectedProducts) {
    count += quantity;
    total += product.price_iqd * quantity;
    const item = makeElement("div", "cart-item");
    const image = document.createElement("img");
    image.src = assetUrl(product.image);
    image.alt = "";
    const details = makeElement("div");
    details.append(
      makeElement("span", "cart-item-name", product.name),
      makeElement("span", "cart-item-price", formatPrice(product.price_iqd * quantity)),
    );
    const controls = makeElement("div", "quantity-control");
    const decrement = makeElement("button", "", "−");
    decrement.type = "button";
    decrement.setAttribute("aria-label", `کەمکردنەوەی ${product.name}`);
    decrement.addEventListener("click", () => changeQuantity(product.id, -1));
    const amount = makeElement("span", "", String(quantity));
    const increment = makeElement("button", "", "+");
    increment.type = "button";
    increment.setAttribute("aria-label", `زیادکردنی ${product.name}`);
    increment.addEventListener("click", () => changeQuantity(product.id, 1));
    controls.append(decrement, amount, increment);
    item.append(image, details, controls);
    cartItemsElement.append(item);
  }

  cartCountElement.textContent = String(count);
  cartTotalElement.textContent = formatPrice(total);
  checkoutButton.disabled = count === 0;
}

async function loadProducts() {
  try {
    const response = await fetch(`${apiBaseUrl}/api/products`);
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const data = await response.json();
    if (!Array.isArray(data.products)) throw new Error("Invalid product response");
    products.push(...data.products);
    restoreCart();
    for (const productId of cart.keys()) {
      if (!products.some((product) => product.id === productId)) cart.delete(productId);
    }
    saveCart();
    renderProducts();
    renderCart();
  } catch (error) {
    console.error("Unable to load the product catalog:", error);
    catalogStatus.textContent = "نەتوانرا بەرهەمەکان بار بکرێن. سێرڤەرەکە بپشکنە و پەڕەکە نوێ بکەرەوە.";
  }
}

document.querySelectorAll(".filter-button").forEach((button) => {
  button.addEventListener("click", () => {
    activeCategory = button.dataset.category;
    document.querySelectorAll(".filter-button").forEach((filter) => {
      const isActive = filter === button;
      filter.classList.toggle("active", isActive);
      filter.setAttribute("aria-pressed", String(isActive));
    });
    renderProducts();
  });
});

searchInput.addEventListener("input", renderProducts);
document.querySelector("#cart-toggle").addEventListener("click", () => {
  cartPanel.classList.add("is-open");
  document.querySelector("#cart-close").focus();
});
document.querySelector("#cart-close").addEventListener("click", () => {
  cartPanel.classList.remove("is-open");
  document.querySelector("#cart-toggle").focus();
});
checkoutButton.addEventListener("click", () => {
  formError.textContent = "";
  checkoutForm.reset();
  checkoutDialog.showModal();
});
document.querySelector("#checkout-close").addEventListener("click", () => checkoutDialog.close());
checkoutDialog.addEventListener("click", (event) => {
  if (event.target === checkoutDialog) checkoutDialog.close();
});

checkoutForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!checkoutForm.reportValidity()) return;

  submitOrderButton.disabled = true;
  submitOrderButton.textContent = "داواکارییەکەت دەنێردرێت...";
  formError.textContent = "";
  const formData = new FormData(checkoutForm);
  const payload = {
    name: formData.get("name"),
    phone: formData.get("phone"),
    address: formData.get("address"),
    items: [...cart.entries()].map(([product_id, quantity]) => ({ product_id, quantity })),
  };

  try {
    const response = await fetch(`${apiBaseUrl}/api/orders`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "ناردنی داواکاری سەرکەوتوو نەبوو.");
    cart.clear();
    saveCart();
    renderCart();
    checkoutDialog.close();
    cartPanel.classList.remove("is-open");
    showToast(`داواکارییەکەت تۆمارکرا: ${result.reference} · ${formatPrice(result.total_iqd)}`);
  } catch (error) {
    formError.textContent = error instanceof Error ? error.message : "نەتوانرا داواکارییەکە بنێردرێت.";
  } finally {
    submitOrderButton.disabled = false;
    submitOrderButton.textContent = "ناردنی داواکاری";
  }
});

loadProducts();
