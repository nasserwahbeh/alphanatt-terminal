import { useSearchParams } from 'react-router';

/** Setter for one search param that keeps the others and the scroll position. */
export const useSearchParamSetter = (name: string) => {
    const [, setSearchParams] = useSearchParams();

    return (value: string) => {
        setSearchParams(
            (current) => {
                current.set(name, value);

                return current;
            },
            { replace: true, preventScrollReset: true },
        );
    };
};
