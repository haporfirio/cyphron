import { useEffect } from "react";
import { useNavigate } from "react-router";
import { Navbar } from "@/components/landing/Navbar";
import { Hero } from "@/components/landing/Hero";
import { ProblemStats } from "@/components/landing/ProblemStats";
import { BeforeAfter } from "@/components/landing/BeforeAfter";
import { Features3Pillars } from "@/components/landing/Features3Pillars";
import { HowItWorksSteps } from "@/components/landing/HowItWorksSteps";
import { ProductPreview } from "@/components/landing/ProductPreview";
import { Testimonials } from "@/components/landing/Testimonials";
import { FAQAccordion } from "@/components/landing/FAQAccordion";
import { CTAFinal } from "@/components/landing/CTAFinal";
import { Footer } from "@/components/landing/Footer";
import AnimatedLandingLayout from "@/components/landing/AnimatedLandingLayout";

export function LandingPage() {
  const navigate = useNavigate();

  // Supabase password recovery emails sent from the Dashboard use the
  // project's Site URL as the redirect target ("/"), regardless of the
  // redirectTo the app passes when it calls resetPasswordForEmail itself.
  // When a recovery link lands here, the hash carries access_token +
  // type=recovery — forward that hash to /reset-password so the dedicated
  // page shows the "definir nova senha" form instead of the landing.
  useEffect(() => {
    const hash = window.location.hash;
    if (hash.includes("type=recovery") || hash.includes("access_token")) {
      navigate("/reset-password" + hash, { replace: true });
    }
  }, [navigate]);

  return (
    <AnimatedLandingLayout>
      <Navbar />
      <main>
        <Hero />
        <ProblemStats />
        <BeforeAfter />
        <div id="features">
          <Features3Pillars />
        </div>
        <HowItWorksSteps />
        <div id="preview">
          <ProductPreview />
        </div>
        <Testimonials />
        <FAQAccordion />
        <CTAFinal />
      </main>
      <Footer />
    </AnimatedLandingLayout>
  );
}
