import { Link } from "react-router-dom";
import {
  ArrowRight,
  BarChart3,
  Check,
  Database,
  FileSearch,
  Lock,
  ShieldCheck,
  Sparkles,
  Star,
  Terminal,
  X,
  Zap,
} from "lucide-react";
import { BrandLogo, LandingNavbar } from "../components/Navbar";

const MARQUEE_BRANDS = [
  "ACME CORP",
  "GLOBEX",
  "SOYLENT LABS",
  "INITECH",
  "UMBRELLA",
  "STARK IND",
  "WAYNE ENT",
  "HOOLI",
];

const FEATURES = [
  {
    icon: Sparkles,
    title: "Plain-English Queries",
    desc: "Ask business questions in everyday language. dlite translates intent into schema-grounded SQL in seconds.",
  },
  {
    icon: ShieldCheck,
    title: "SQLGlot AST Guardrails",
    desc: "Every generated query is parsed and checked against your table allow-list. Zero mutations, zero stacked queries.",
  },
  {
    icon: Database,
    title: "Read-Only Execution",
    desc: "Queries run exclusively over least-privilege read-only credentials with strict row caps and query timeouts.",
  },
  {
    icon: BarChart3,
    title: "Instant Charts & Tables",
    desc: "Switch between crisp data tables and Bar, Line, or Pie visualizations automatically matched to your columns.",
  },
  {
    icon: Terminal,
    title: "100% SQL Transparency",
    desc: "Expand the generated SQL, review assumptions, and verify every number against returned rows with zero hallucinations.",
  },
  {
    icon: FileSearch,
    title: "Full Audit & History",
    desc: "Every question, validation decision, duration, and admin policy change is saved in an immutable audit trail.",
  },
];

const TESTIMONIALS = [
  {
    quote:
      "Our operations team used to wait 3 days for simple SQL pulls. With dlite, they answer quarterly revenue questions in 10 seconds.",
    author: "Maya Lin",
    role: "VP of Operations, Acme Corp",
  },
  {
    quote:
      "I sleep easy knowing the SQLGlot validator blocks non-SELECT statements and restricted tables before anything touches Postgres.",
    author: "Jordan Vance",
    role: "Head of Data Platform, Globex",
  },
  {
    quote:
      "Having the generated SQL and plain-English summary side-by-side makes executive reviews fast, transparent, and trustworthy.",
    author: "Alex Rivera",
    role: "Lead Analytics Engineer, Initech",
  },
];

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-[#ffffff] text-[#000000]">
      <LandingNavbar />

      {/* Hero Section */}
      <section className="pt-32 pb-20 lg:pt-36 lg:pb-24 bg-yellow-dots border-b-2 border-black">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 grid grid-cols-1 lg:grid-cols-12 gap-12 items-center">
          {/* Left Column */}
          <div className="lg:col-span-6 space-y-7">
            <div className="inline-flex items-center gap-2 bg-white border-2 border-black rounded-full px-4 py-1.5 neo-shadow-4">
              <span className="w-2.5 h-2.5 rounded-full bg-[#171e19]" />
              <span className="text-xs sm:text-sm font-bold tracking-tight uppercase">
                NEW: AI Content Assistant 2.0
              </span>
            </div>

            <h1 className="font-display text-5xl sm:text-7xl lg:text-8xl font-extrabold tracking-tighter leading-[0.95] text-black">
              Ask Your Data.{" "}
              <span className="text-stroke-black">Safe SQL</span>{" "}
              Answers.
            </h1>

            <p className="text-lg sm:text-xl font-medium text-black max-w-xl leading-relaxed">
              dlite converts plain-English business questions into validated,
              read-only SQL queries—delivering verified tables, charts, and
              audit trails in one Neo-Brutalist workspace.
            </p>

            <div className="flex flex-wrap items-center gap-4 pt-2">
              <Link
                to="/login"
                className="neo-push-btn font-bold text-base inline-flex items-center gap-2"
              >
                <span>Start Free Trial</span>
                <ArrowRight className="w-5 h-5" />
              </Link>
              <Link
                to="/workspace"
                className="neo-btn-4 bg-white text-black px-7 py-4 font-bold text-base inline-flex items-center gap-2"
              >
                <span>Launch Workspace</span>
              </Link>
            </div>
          </div>

          {/* Right Column: Browser Mockup Dashboard */}
          <div className="lg:col-span-6">
            <div className="bg-white border-2 border-black rounded-2xl neo-shadow-12 overflow-hidden">
              {/* Browser Header Bar */}
              <div className="bg-black px-4 py-3 flex items-center justify-between border-b-2 border-black">
                <div className="flex items-center gap-2">
                  <span className="w-3.5 h-3.5 rounded-full bg-[#ff5f57] inline-block" />
                  <span className="w-3.5 h-3.5 rounded-full bg-[#febc2e] inline-block" />
                  <span className="w-3.5 h-3.5 rounded-full bg-[#28c840] inline-block" />
                </div>
                <div className="bg-[#171e19] text-[#b7c6c2] text-xs font-bold px-3 py-1 rounded-md border border-[#b7c6c2]/30">
                  app.dlite.io/workspace
                </div>
                <div className="w-12" />
              </div>

              {/* Dashboard Content */}
              <div className="p-5 sm:p-6 space-y-4 bg-white">
                <div className="bg-[#ffe17c] border-2 border-black rounded-xl p-3.5 flex items-center justify-between gap-3">
                  <div className="text-xs sm:text-sm font-bold truncate">
                    “Which department had the highest sales last quarter?”
                  </div>
                  <span className="shrink-0 bg-black text-[#ffe17c] text-xs font-bold px-2.5 py-1 rounded-lg">
                    VERIFIED SQL
                  </span>
                </div>

                <div className="grid grid-cols-2 gap-4">
                  <div className="bg-[#b7c6c2] border-2 border-black rounded-xl p-4">
                    <div className="text-xs font-bold uppercase tracking-wider text-black/80">
                      Top Department
                    </div>
                    <div className="font-display text-2xl font-extrabold tracking-tighter mt-1">
                      AI &amp; Automation
                    </div>
                    <div className="text-xs font-bold mt-2 inline-block bg-white border-2 border-black rounded-md px-2 py-0.5">
                      \$148,920 Q3
                    </div>
                  </div>

                  <div className="bg-[#171e19] text-white border-2 border-black rounded-xl p-4">
                    <div className="text-xs font-bold uppercase tracking-wider text-[#b7c6c2]">
                      Safety Boundary
                    </div>
                    <div className="font-display text-2xl font-extrabold tracking-tighter text-[#ffe17c] mt-1">
                      100% Read-Only
                    </div>
                    <div className="text-xs font-bold text-[#b7c6c2] mt-2">
                      AST Validated · 18ms
                    </div>
                  </div>
                </div>

                {/* Stylized Revenue Bars */}
                <div className="bg-white border-2 border-black rounded-xl p-4">
                  <div className="flex items-center justify-between mb-3">
                    <span className="text-xs font-bold uppercase tracking-wider">
                      Quarterly Department Revenue
                    </span>
                    <span className="text-xs font-bold bg-[#b7c6c2] border-2 border-black rounded-md px-2 py-0.5">
                      BAR CHART
                    </span>
                  </div>
                  <div className="flex items-end gap-3 h-24 pt-2">
                    {[
                      { label: "AI", h: "h-20", bg: "bg-[#ffe17c]" },
                      { label: "Cloud", h: "h-16", bg: "bg-[#b7c6c2]" },
                      { label: "Fin", h: "h-12", bg: "bg-[#171e19]" },
                      { label: "Retail", h: "h-10", bg: "bg-[#ffe17c]" },
                      { label: "Health", h: "h-8", bg: "bg-[#b7c6c2]" },
                    ].map((bar) => (
                      <div key={bar.label} className="flex-1 flex flex-col items-center gap-1">
                        <div
                          className={`w-full ${bar.h} ${bar.bg} border-2 border-black rounded-t-md`}
                        />
                        <span className="text-[11px] font-bold">{bar.label}</span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Social Proof Marquee */}
      <section className="bg-[#171e19] border-b-2 border-black py-6 overflow-hidden">
        <div className="marquee-track">
          {[...MARQUEE_BRANDS, ...MARQUEE_BRANDS].map((brand, idx) => (
            <span
              key={idx}
              className="font-display text-2xl sm:text-3xl font-extrabold tracking-tighter text-[#b7c6c2] opacity-50 mx-10 whitespace-nowrap"
            >
              {brand}
            </span>
          ))}
        </div>
      </section>

      {/* Problem vs Solution */}
      <section id="problem-solution" className="py-20 bg-[#ffffff]">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center max-w-2xl mx-auto mb-14">
            <span className="inline-block bg-[#b7c6c2] border-2 border-black rounded-full px-4 py-1 text-xs font-bold uppercase tracking-wider mb-3">
              Problem vs Solution
            </span>
            <h2 className="font-display text-4xl sm:text-5xl font-extrabold tracking-tighter">
              Stop Waiting on SQL Tickets.
            </h2>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-8 items-stretch">
            {/* Card A: Problem */}
            <div className="bg-[#f4f4f5] border-2 border-dashed border-gray-400 rounded-3xl p-8 opacity-70">
              <div className="inline-block bg-white border-2 border-gray-400 rounded-full px-3.5 py-1 text-xs font-bold uppercase mb-5">
                The Old Bottleneck
              </div>
              <h3 className="font-display text-3xl font-extrabold tracking-tighter mb-6">
                Manual Reporting &amp; Unchecked AI
              </h3>
              <ul className="space-y-4 font-bold text-base">
                {[
                  "Business teams wait days for simple SQL queries",
                  "Analysts drown in repetitive ad-hoc requests",
                  "Raw LLM prompts risk DROP/DELETE or leaked tables",
                  "Zero audit trail on who queried sensitive data",
                ].map((item) => (
                  <li key={item} className="flex items-start gap-3">
                    <span className="w-6 h-6 shrink-0 rounded-md bg-white border-2 border-gray-500 flex items-center justify-center mt-0.5">
                      <X className="w-4 h-4 text-gray-700" />
                    </span>
                    <span>{item}</span>
                  </li>
                ))}
              </ul>
            </div>

            {/* Card B: Solution */}
            <div className="bg-[#ffe17c] border-2 border-black rounded-3xl p-8 neo-shadow-8">
              <div className="inline-block bg-black text-[#ffe17c] border-2 border-black rounded-full px-3.5 py-1 text-xs font-bold uppercase mb-5">
                The dlite Standard
              </div>
              <h3 className="font-display text-3xl font-extrabold tracking-tighter mb-6">
                Validated Self-Service Analytics
              </h3>
              <ul className="space-y-4 font-bold text-base">
                {[
                  "Ask questions in plain English and get answers in seconds",
                  "Schema-grounded SQL restricted to approved tables only",
                  "SQLGlot AST validator + read-only DB credentials",
                  "Automatic charts, SQL inspection, and full audit logs",
                ].map((item) => (
                  <li key={item} className="flex items-start gap-3">
                    <span className="w-6 h-6 shrink-0 rounded-md bg-black text-[#ffe17c] border-2 border-black flex items-center justify-center mt-0.5">
                      <Check className="w-4 h-4" />
                    </span>
                    <span>{item}</span>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      </section>

      {/* Feature Grid */}
      <section id="features" className="py-20 bg-yellow-dots border-y-2 border-black">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="max-w-2xl mb-14">
            <span className="inline-block bg-white border-2 border-black rounded-full px-4 py-1 text-xs font-bold uppercase tracking-wider mb-3">
              Core Capabilities
            </span>
            <h2 className="font-display text-4xl sm:text-5xl font-extrabold tracking-tighter">
              Built for Speed, Safety, and Clarity.
            </h2>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {FEATURES.map((feat) => {
              const Icon = feat.icon;
              return (
                <div
                  key={feat.title}
                  className="group bg-white border-2 border-black rounded-2xl p-6 neo-shadow-4 transition-transform duration-150 hover:-translate-y-1"
                >
                  <div className="w-16 h-16 bg-[#b7c6c2] group-hover:bg-[#ffe17c] border-2 border-black rounded-xl flex items-center justify-center mb-5 transition-colors duration-150">
                    <Icon className="w-7 h-7 text-black" />
                  </div>
                  <h3 className="font-display text-2xl font-extrabold tracking-tighter mb-2">
                    {feat.title}
                  </h3>
                  <p className="text-sm font-medium text-black/80 leading-relaxed">
                    {feat.desc}
                  </p>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* How It Works */}
      <section id="how-it-works" className="py-20 bg-[#171e19] text-white border-b-2 border-black">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center max-w-2xl mx-auto mb-16">
            <span className="inline-block bg-[#b7c6c2] text-black border-2 border-black rounded-full px-4 py-1 text-xs font-bold uppercase tracking-wider mb-3">
              How It Works
            </span>
            <h2 className="font-display text-4xl sm:text-5xl font-extrabold tracking-tighter">
              Three Steps from Question to Insight.
            </h2>
          </div>

          <div className="relative grid grid-cols-1 md:grid-cols-3 gap-10 items-start">
            {/* Dark gray connecting horizontal line on desktop */}
            <div className="hidden md:block absolute top-12 left-[16%] right-[16%] h-1 bg-[#272727] z-0" />

            {[
              {
                num: "01",
                title: "Ask in Plain English",
                desc: "Select an approved data source and type your business question—no SQL syntax required.",
                ring: "border-[#b7c6c2] text-[#b7c6c2]",
              },
              {
                num: "02",
                title: "Parse & Validate SQL",
                desc: "Our AI adapter drafts a query from live schema metadata, then SQLGlot enforces read-only allow-list rules.",
                ring: "border-[#ffe17c] text-[#ffe17c]",
              },
              {
                num: "03",
                title: "Visualize & Audit",
                desc: "Inspect the returned table, toggle Bar/Line/Pie charts, expand the exact SQL, and log feedback.",
                ring: "border-[#ffffff] text-[#ffffff]",
              },
            ].map((step) => (
              <div key={step.num} className="relative z-10 flex flex-col items-center text-center">
                <div
                  className={`w-24 h-24 rounded-full bg-[#171e19] border-4 ${step.ring} flex items-center justify-center font-display text-3xl font-extrabold mb-6`}
                >
                  {step.num}
                </div>
                <h3 className="font-display text-2xl font-extrabold tracking-tighter mb-2">
                  {step.title}
                </h3>
                <p className="text-sm text-[#b7c6c2] max-w-xs leading-relaxed">
                  {step.desc}
                </p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Use Case Personas */}
      <section id="personas" className="py-20 bg-[#ffffff] border-b-2 border-black">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="max-w-2xl mb-14">
            <span className="inline-block bg-[#ffe17c] border-2 border-black rounded-full px-4 py-1 text-xs font-bold uppercase tracking-wider mb-3">
              Use Cases &amp; Roles
            </span>
            <h2 className="font-display text-4xl sm:text-5xl font-extrabold tracking-tighter">
              Designed for Every Role in the Loop.
            </h2>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            {/* Card 1: Sage */}
            <div className="bg-[#b7c6c2] border-2 border-black rounded-2xl p-7 flex flex-col justify-between">
              <div>
                <span className="inline-block bg-white text-black border-2 border-black rounded-full px-3.5 py-1 text-xs font-bold uppercase mb-5">
                  Business Users
                </span>
                <h3 className="font-display text-2xl font-extrabold tracking-tighter mb-3">
                  Self-Serve Answers Without Tickets
                </h3>
                <p className="text-sm font-medium leading-relaxed">
                  Explore quarterly sales, top products, and regional trends in
                  plain English with zero SQL knowledge required.
                </p>
              </div>
              <div className="mt-6 pt-4 border-t-2 border-black text-xs font-bold uppercase">
                Question → Answer + Chart
              </div>
            </div>

            {/* Card 2: Yellow with 8px hard shadow */}
            <div className="bg-[#ffe17c] border-2 border-black rounded-2xl p-7 neo-shadow-8 flex flex-col justify-between">
              <div>
                <span className="inline-block bg-white text-black border-2 border-black rounded-full px-3.5 py-1 text-xs font-bold uppercase mb-5">
                  Data Analysts
                </span>
                <h3 className="font-display text-2xl font-extrabold tracking-tighter mb-3">
                  Inspect SQL &amp; Quality Feedback
                </h3>
                <p className="text-sm font-medium leading-relaxed">
                  Review team query history, verify generated SQL assumptions,
                  and refine metric definitions across the org.
                </p>
              </div>
              <div className="mt-6 pt-4 border-t-2 border-black text-xs font-bold uppercase">
                Team History + Verification
              </div>
            </div>

            {/* Card 3: Dark Gray #272727 with white text */}
            <div className="bg-[#272727] text-white border-2 border-black rounded-2xl p-7 flex flex-col justify-between">
              <div>
                <span className="inline-block bg-white text-black border-2 border-black rounded-full px-3.5 py-1 text-xs font-bold uppercase mb-5">
                  Administrators
                </span>
                <h3 className="font-display text-2xl font-extrabold tracking-tighter mb-3">
                  Allow-Lists, RBAC &amp; Audit Logs
                </h3>
                <p className="text-sm text-gray-200 leading-relaxed">
                  Control approved schemas and tables, manage user roles, and
                  audit every query execution from one console.
                </p>
              </div>
              <div className="mt-6 pt-4 border-t-2 border-white/25 text-xs font-bold uppercase text-[#ffe17c]">
                Zero-Trust Governance
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Testimonials */}
      <section className="py-20 bg-[#b7c6c2] border-b-2 border-black">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center max-w-2xl mx-auto mb-14">
            <h2 className="font-display text-4xl sm:text-5xl font-extrabold tracking-tighter">
              Trusted by Fast-Moving Teams.
            </h2>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            {TESTIMONIALS.map((t) => (
              <div
                key={t.author}
                className="bg-white border-2 border-black rounded-tr-3xl rounded-bl-3xl rounded-tl-[2px] rounded-br-[2px] p-7 neo-shadow-4 flex flex-col justify-between"
              >
                <div>
                  <div className="flex items-center gap-1 mb-4">
                    {Array.from({ length: 5 }).map((_, idx) => (
                      <Star
                        key={idx}
                        className="w-5 h-5 fill-[#ffbc2e] text-[#ffbc2e]"
                      />
                    ))}
                  </div>
                  <p className="font-medium text-base leading-relaxed mb-6">
                    “{t.quote}”
                  </p>
                </div>
                <div>
                  <div className="font-display font-extrabold text-lg">
                    {t.author}
                  </div>
                  <div className="text-xs font-bold text-black/70 uppercase">
                    {t.role}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Final CTA */}
      <section className="py-20 bg-yellow-dots border-b-2 border-black">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 text-center">
          <h2 className="font-display text-4xl sm:text-6xl font-extrabold tracking-tighter mb-6">
            Ready to Turn Questions Into Verified SQL?
          </h2>
          <p className="text-lg font-medium max-w-xl mx-auto mb-8">
            Sign in with a pre-seeded Business, Analyst, or Admin account and
            run live analytics in seconds.
          </p>
          <div className="flex flex-wrap justify-center gap-4">
            <Link
              to="/login"
              className="neo-push-btn font-bold text-base inline-flex items-center gap-2"
            >
              <Lock className="w-5 h-5" />
              <span>Open dlite Now</span>
            </Link>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="bg-[#171e19] text-white py-14">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-10">
          <div className="space-y-4">
            <BrandLogo dark />
            <p className="text-sm text-[#b7c6c2] leading-relaxed">
              Natural Language SQL Analytics with strict AST validation,
              read-only execution, and Neo-Brutalist clarity.
            </p>
          </div>

          <div>
            <h4 className="font-display font-extrabold text-lg mb-4">Product</h4>
            <ul className="space-y-2 text-sm text-[#b7c6c2]">
              <li><a href="#features" className="hover:text-[#ffe17c]">Features</a></li>
              <li><a href="#how-it-works" className="hover:text-[#ffe17c]">How It Works</a></li>
              <li><a href="#personas" className="hover:text-[#ffe17c]">Use Cases</a></li>
              <li><Link to="/workspace" className="hover:text-[#ffe17c]">Analytics Workspace</Link></li>
            </ul>
          </div>

          <div>
            <h4 className="font-display font-extrabold text-lg mb-4">Security</h4>
            <ul className="space-y-2 text-sm text-[#b7c6c2]">
              <li>Read-Only SQL Validation</li>
              <li>Schema Allow-List Guardrails</li>
              <li>Role-Based Access Control</li>
              <li>Immutable Audit Trail</li>
            </ul>
          </div>

          <div>
            <h4 className="font-display font-extrabold text-lg mb-4">Connect</h4>
            <div className="flex items-center gap-3">
              {[
                { label: "GH", title: "GitHub" },
                { label: "X", title: "X / Twitter" },
                { label: "IN", title: "LinkedIn" },
              ].map((soc) => (
                <a
                  key={soc.label}
                  href="#top"
                  title={soc.title}
                  className="w-10 h-10 bg-[#272727] border-2 border-gray-400 rounded-lg flex items-center justify-center text-xs font-bold text-white hover:bg-[#ffe17c] hover:text-black hover:border-black transition-colors"
                >
                  {soc.label}
                </a>
              ))}
            </div>
            <p className="text-xs text-[#b7c6c2]/70 mt-6">
              © {new Date().getFullYear()} dlite Analytics. All rights reserved.
            </p>
          </div>
        </div>
      </footer>
    </div>
  );
}
