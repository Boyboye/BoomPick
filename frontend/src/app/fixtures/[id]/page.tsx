import FixtureAnalysisClient from "./FixtureAnalysisClient";

// Next.js 16 passes route params as a Promise.
export default async function FixtureDetailPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  return <FixtureAnalysisClient fixtureId={id} />;
}
