function DashboardSection({ title, subtitle, children, className = "" }) {
  return (
    <section
      className={`bg-white rounded-2xl border border-gray-200 shadow-sm p-6 ${className}`}
    >
      <div className="mb-6">
        <h2 className="text-lg font-semibold text-gray-900">{title}</h2>

        {subtitle && <p className="mt-1 text-sm text-gray-500">{subtitle}</p>}
      </div>

      {children}
    </section>
  );
}

export default DashboardSection;
