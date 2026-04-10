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
