import type { MetaDescriptor } from 'react-router';

interface PageDescription {
    /** Name of the page, without the site name. */
    title: string;
    description: string;
}

/** Title, search snippet and link preview of a page that should be found. */
export const describePage = ({ title, description }: PageDescription): MetaDescriptor[] => [
    { title: `${title} · AlphaNatt` },
    { name: 'description', content: description },
    { property: 'og:title', content: title },
    { property: 'og:description', content: description },
    { property: 'og:site_name', content: 'AlphaNatt Terminal' },
    { property: 'og:type', content: 'website' },
];
