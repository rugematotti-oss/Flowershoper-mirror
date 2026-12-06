const PALETTE = ['#f6d365', '#a8e6cf', '#ffd3b6', '#dcedc1', '#c3bef0', '#ffaaa5', '#b5ead7'];

const colorFor = (text) => PALETTE[[...text].reduce((h, c) => h + c.charCodeAt(0), 0) % PALETTE.length];

export default function ProductImage({ product, size = 'md' }) {
  if (product.image) {
    return <img className={`pimg pimg--${size}`} src={product.image} alt="" loading="lazy" />;
  }
  return (
    <div className={`pimg pimg--${size} pimg--placeholder`} style={{ background: colorFor(product.category) }} aria-hidden="true">
      {product.name.charAt(0).toUpperCase()}
    </div>
  );
}
