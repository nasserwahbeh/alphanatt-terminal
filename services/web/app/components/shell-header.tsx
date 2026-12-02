import { ArrowUpRight, Menu, Search, UserRound } from 'lucide-react';
import { lazy, Suspense, useEffect, useState } from 'react';
import { Link, NavLink, useLocation } from 'react-router';
import { Drawer } from 'vaul';
import { cn } from '~/cn';
import { Button } from './button';
import { REPOSITORY_URL } from '~/repository';
import { Logo } from './logo';

const loadSearch = () => import('./command-search');

/** Split out because every page would otherwise pay for it against its bundle budget. */
const CommandSearch = lazy(async () => ({ default: (await loadSearch()).CommandSearch }));

const DESTINATIONS = [
    { to: '/', label: 'Markets' },
    { to: '/charts', label: 'Charts' },
    { to: '/indicators', label: 'Indicators' },
];

interface ShellHeaderProps {
    /** Name of the signed-in user, or `null` for a visitor. */
    userName: string | null;
}

const AccountLink = ({ userName }: ShellHeaderProps) =>
    userName === null ? (
        <Button asChild>
            <Link to="/sign-in">Sign in</Link>
        </Button>
    ) : (
        <Button asChild variant="ghost">
            <Link to="/account" viewTransition>
                <UserRound aria-hidden />
                <span className="max-w-32 truncate">{userName}</span>
            </Link>
        </Button>
    );

const RepositoryLink = () => (
    <Button asChild variant="ghost">
        <a href={REPOSITORY_URL} target="_blank" rel="noreferrer">
            GitHub
            <ArrowUpRight aria-hidden />
        </a>
    </Button>
);

export const ShellHeader = ({ userName }: ShellHeaderProps) => {
    const [isSearchOpen, setIsSearchOpen] = useState(false);
    const [hasOpenedSearch, setHasOpenedSearch] = useState(false);
    const { key } = useLocation();

    const openSearch = () => {
        setHasOpenedSearch(true);
        setIsSearchOpen(true);
    };

    useEffect(() => {
        const onKeyDown = (event: KeyboardEvent) => {
            if (event.key.toLowerCase() === 'k' && (event.metaKey || event.ctrlKey)) {
                event.preventDefault();
                setHasOpenedSearch(true);
                setIsSearchOpen(true);
            }
        };

        window.addEventListener('keydown', onKeyDown);

        return () => {
            window.removeEventListener('keydown', onKeyDown);
        };
    }, []);

    return (
        <header className="aln-material sticky top-0 z-(--z-aln-sticky) border-b border-aln-line">
            <div className="flex h-12 items-center gap-4 px-4">
                <Logo />

                <nav aria-label="Main" className="hidden gap-1 md:flex">
                    {DESTINATIONS.map((destination) => (
                        <NavLink
                            key={destination.to}
                            to={destination.to}
                            end={destination.to === '/'}
                            prefetch="intent"
                            viewTransition
                            className={({ isActive }) =>
                                cn(
                                    'rounded-aln-control px-3 py-1 text-aln-body font-medium text-aln-text-secondary transition-colors duration-100 hover:text-aln-text active:bg-aln-pressed',
                                    isActive && 'bg-aln-hover text-aln-text',
                                )
                            }
                        >
                            {destination.label}
                        </NavLink>
                    ))}
                </nav>

                <div className="ms-auto flex items-center gap-2">
                    <Button
                        variant="ghost"
                        className="bg-aln-hover md:w-56 md:justify-start"
                        onPointerEnter={() => void loadSearch()}
                        onFocus={() => void loadSearch()}
                        onClick={openSearch}
                    >
                        <Search aria-hidden />
                        <span className="sr-only md:not-sr-only">Search</span>
                        <kbd className="ms-auto hidden font-sans text-aln-caption text-aln-text-muted md:block">
                            Ctrl K
                        </kbd>
                    </Button>

                    <div className="hidden gap-2 md:flex">
                        <RepositoryLink />
                        <AccountLink userName={userName} />
                    </div>

                    <Drawer.Root key={key}>
                        <Drawer.Trigger asChild>
                            <Button
                                variant="ghost"
                                size="icon"
                                aria-label="Open menu"
                                className="md:hidden"
                            >
                                <Menu aria-hidden />
                            </Button>
                        </Drawer.Trigger>
                        <Drawer.Portal>
                            <Drawer.Overlay className="fixed inset-0 z-(--z-aln-modal) bg-aln-scrim" />
                            <Drawer.Content
                                aria-describedby={undefined}
                                className="fixed inset-x-0 bottom-0 z-(--z-aln-modal) grid gap-4 rounded-t-aln-sheet border-t border-aln-line bg-aln-raised p-4 pb-8"
                            >
                                <Drawer.Handle className="bg-aln-outline" />
                                <Drawer.Title className="sr-only">Menu</Drawer.Title>
                                <nav aria-label="Main" className="grid gap-1">
                                    {DESTINATIONS.map((destination) => (
                                        <NavLink
                                            key={destination.to}
                                            to={destination.to}
                                            end={destination.to === '/'}
                                            className={({ isActive }) =>
                                                cn(
                                                    'grid h-11 items-center rounded-aln-control px-3 text-aln-title text-aln-text-secondary active:bg-aln-pressed',
                                                    isActive && 'bg-aln-hover text-aln-text',
                                                )
                                            }
                                        >
                                            {destination.label}
                                        </NavLink>
                                    ))}
                                </nav>
                                <div className="grid grid-cols-2 gap-2">
                                    <RepositoryLink />
                                    <AccountLink userName={userName} />
                                </div>
                            </Drawer.Content>
                        </Drawer.Portal>
                    </Drawer.Root>
                </div>
            </div>

            {hasOpenedSearch && (
                <Suspense>
                    <CommandSearch isOpen={isSearchOpen} onOpenChange={setIsSearchOpen} />
                </Suspense>
            )}
        </header>
    );
};
