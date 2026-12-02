import { Link } from 'react-router';

/** Wordmark linking home. */
export const Logo = () => (
    <Link to="/" className="flex items-center gap-2 rounded-aln-control" viewTransition>
        <img src="/favicon.svg" alt="" width={20} height={20} />
        <span className="text-aln-reading font-semibold">AlphaNatt</span>
    </Link>
);
