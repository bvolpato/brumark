import { Link, type LinkProps } from 'react-router-dom';
import { suitePath } from '../suiteSelection';
import { useSuite } from '../useSuite';

export function SuiteLink({ to, ...props }: LinkProps) {
  const { suite } = useSuite();
  const target = typeof to === 'string'
    ? suitePath(to, suite)
    : { ...to, search: new URLSearchParams({ ...Object.fromEntries(new URLSearchParams(to.search)), suite }).toString() };
  return <Link to={target} {...props} />;
}
