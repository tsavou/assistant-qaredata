import "./globals.css";

export const metadata = {
  title: "QareData – Assistant IA de Maintenance",
  description:
    "Assistant IA intelligent pour la gestion de maintenance immobilière. Interrogez vos données de copropriétés, équipements et interventions en langage naturel.",
};

export default function RootLayout({ children }) {
  return (
    <html lang="fr">
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link
          rel="preconnect"
          href="https://fonts.gstatic.com"
          crossOrigin="anonymous"
        />
      </head>
      <body>{children}</body>
    </html>
  );
}
