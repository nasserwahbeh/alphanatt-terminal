import { useEffect, useRef } from 'react';

const INVALID_TARGET = '[aria-invalid="true"], [role="alert"]';

/** Moves focus to the first problem in the form each time a submission fails. */
export const useFocusOnError = (failure: unknown) => {
    const formRef = useRef<HTMLFormElement>(null);

    useEffect(() => {
        if (failure) {
            formRef.current?.querySelector<HTMLElement>(INVALID_TARGET)?.focus();
        }
    }, [failure]);

    return formRef;
};
