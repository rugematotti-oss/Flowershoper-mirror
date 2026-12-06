import ProductCard from './ProductCard.jsx';

export default function RecommendationSection({ section }) {
  const headingId = `reco-${section.key}`;
  return (
    <section className="reco" aria-labelledby={headingId}>
      <h2 id={headingId}>{section.title}</h2>
      <ul className="reco__list">
        {section.items.map(({ product, reason }) => (
          <li key={product.id}>
            <ProductCard product={product} reason={reason} origin={`reco:${section.key}`} />
          </li>
        ))}
      </ul>
    </section>
  );
}
