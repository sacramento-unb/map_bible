import type { Metadata } from 'next';
import './globals.css';
export const metadata: Metadata = {title:'Atlas bíblico | Lugares e narrativas',description:'Explore os lugares e os contextos geográficos das narrativas do Novo Testamento.'};
export default function RootLayout({children}:{children:React.ReactNode}) { return <html lang="pt-BR"><body>{children}</body></html>; }
