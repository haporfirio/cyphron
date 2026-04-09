import { Navbar } from "@/components/landing/Navbar";
import { Hero } from "@/components/landing/Hero";
import { Features3Pillars } from "@/components/landing/Features3Pillars";
import { HowItWorksSteps } from "@/components/landing/HowItWorksSteps";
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
        <div id="features">
          <Features3Pillars />
        </div>
        <div id="como-funciona">
          <HowItWorksSteps />
        </div>
        <div id="faq">
          <FAQAccordion />
        </div>
        <CTAFinal />
      </main>
      <Footer />
    </AnimatedLandingLayout>
  );
}
