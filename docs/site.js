function openLinkedProduct() {
  const id = window.location.hash.slice(1);
  const product = document.getElementById(id);

  if (product instanceof HTMLDetailsElement) {
    product.open = true;
  }
}

window.addEventListener('hashchange', openLinkedProduct);
openLinkedProduct();
