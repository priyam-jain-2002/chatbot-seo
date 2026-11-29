export function productSchema(p, site) {
  const url = new URL(`/products/${p.slug}`, site).href;
  return {
    "@context": "https://schema.org",
    "@type": "Product",
    name: p.name,
    image: [new URL(p.image, site).href],
    description: p.description,
    sku: p.sku,
    brand: { "@type": "Brand", name: "ExampleBrand" },
    offers: {
      "@type": "Offer",
      url,
      price: String(p.price),
      priceCurrency: "INR",
      availability: "https://schema.org/InStock",
      itemCondition: "https://schema.org/NewCondition",
    },
  };
}
