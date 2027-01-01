import DOMPurify from 'dompurify';
import { Link, useNavigate, useOutletContext, useParams, useSearchParams } from 'react-router-dom';
import { api, useApi } from '../api';
import ErrorPage from '../components/ErrorPage';

// File/folder browser. Handles both "/:user/:repo" and "/:user/:repo/tree/*".
export default function RepoCode() {
  const { repo, base, reload } = useOutletContext();
  const { '*': subpath = '' } = useParams();
  const [params, setParams] = useSearchParams();
  const navigate = useNavigate();

  const wanted = params.get('branch') || 'main';
  const { data, error } = useApi(
    `/repos/${repo.owner}/${repo.name}/tree?branch=${encodeURIComponent(wanted)}&path=${encodeURIComponent(subpath)}`
  );

  if (error) return <ErrorPage message={error.message} />;
  if (!data) return null;

  const { branch, branches, items, empty, readme_html } = data;
  const parts = subpath ? subpath.split('/') : [];

  async function toggleStar() {
    try {
      await api(`/repos/${repo.owner}/${repo.name}/star`, { method: 'POST' });
      reload();
    } catch (err) {
      if (err.status === 401) navigate('/login');
    }
  }

  return (
    <>
      <div className="row-between">
        <select value={branch} onChange={(e) => setParams({ branch: e.target.value })}>
          {branches.map((b) => (
            <option key={b} value={b}>{b}</option>
          ))}
        </select>

        <div className="inline">
          <button className="btn secondary" type="button" onClick={toggleStar}>
            {repo.starred ? '★ Starred' : '☆ Star'} ({repo.stars})
          </button>
          {repo.is_owner && (
            <Link className="btn" to={`${base}/add-file?branch=${encodeURIComponent(branch)}`}>
              + Add file
            </Link>
          )}
        </div>
      </div>

      {parts.length > 0 && (
        <p className="crumbs">
          <Link to={`${base}?branch=${encodeURIComponent(branch)}`}>{repo.name}</Link>
          {parts.map((p, i) => (
            <span key={i}>
              {' / '}
              <Link
                to={`${base}/tree/${parts.slice(0, i + 1).join('/')}?branch=${encodeURIComponent(branch)}`}
              >
                {p}
              </Link>
            </span>
          ))}
        </p>
      )}

      {empty ? (
        <div className="card">
          <h3>This repository is empty</h3>
          <p>Click <b>+ Add file</b>, or push from your computer:</p>
          <pre>{`git remote add origin ./repos/${repo.owner}/${repo.name}.git\ngit push -u origin main`}</pre>
        </div>
      ) : (
        <>
          <table className="files">
            <tbody>
              {items.map((i) => (
                <tr key={i.path}>
                  <td className="icon">{i.type === 'dir' ? '📁' : '📄'}</td>
                  <td>
                    <Link
                      to={`${base}/${i.type === 'dir' ? 'tree' : 'blob'}/${i.path}?branch=${encodeURIComponent(branch)}`}
                    >
                      {i.name}
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>

          {readme_html && (
            <div
              className="readme"
              dangerouslySetInnerHTML={{ __html: DOMPurify.sanitize(readme_html) }}
            />
          )}
        </>
      )}
    </>
  );
}
