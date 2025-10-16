import Link from "next/link";

type Feature = {
  title: string;
  description: string;
  href?: string;
  cta?: string;
};

const features: Feature[] = [
  {
    title: "Encontre leads ideais",
    description:
      "Pesquise empresas por segmento, localizacao e sinais de intencao convertendo dados brutos em listas acionaveis.",
    href: "/busca",
    cta: "Ir para busca"
  },
  {
    title: "Automatize interacoes",
    description:
      "Construa fluxos inteligentes com agentes de IA para nutrir relacionamentos em escala sem perder o toque humano."
  },
  {
    title: "Integre com seu stack",
    description:
      "Conecte CRMs, e-mail e ferramentas de enriquecimento para fechar o ciclo de captacao e follow-up."
  }
];

export default function Page() {
  return (
    <section className="space-y-12">
      <div className="grid gap-8 md:grid-cols-3">
        {features.map((feature) => (
          <div
            key={feature.title}
            className="rounded-xl border border-slate-800 bg-slate-900/40 p-6 shadow-lg shadow-slate-950/30 backdrop-blur"
          >
            <h2 className="text-lg font-semibold text-slate-100">
              {feature.title}
            </h2>
            <p className="mt-2 text-sm text-slate-400">{feature.description}</p>
            {feature.href && feature.cta && (
              <div className="mt-4">
                <Link
                  href={feature.href}
                  className="inline-flex items-center rounded-lg border border-sky-500 px-3 py-2 text-sm font-semibold text-sky-400 transition hover:bg-sky-500 hover:text-slate-950 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-sky-300"
                >
                  {feature.cta}
                </Link>
              </div>
            )}
          </div>
        ))}
      </div>

      <div className="rounded-2xl border border-slate-800 bg-gradient-to-br from-slate-900 via-slate-950 to-black p-8">
        <h3 className="text-xl font-semibold text-slate-100">
          Pronto para construir?
        </h3>
        <p className="mt-3 text-sm text-slate-400">
          Combine dados publicos, scraping alinhado a LGPD e modelos generativos
          para montar fluxos de prospeccao personalizados. Este boilerplate ja
          traz Next.js 14, Tailwind CSS e suporte a TypeScript para acelerar o
          desenvolvimento do LeadFinder.
        </p>
      </div>
    </section>
  );
}
