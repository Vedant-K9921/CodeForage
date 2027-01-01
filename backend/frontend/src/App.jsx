import { Routes, Route } from 'react-router-dom';
import { RequireAuth } from './auth';

import Layout from './components/Layout';
import RepoLayout from './components/RepoLayout';
import ErrorPage from './components/ErrorPage';

import Home from './pages/Home';
import Login from './pages/Login';
import Register from './pages/Register';
import Dashboard from './pages/Dashboard';
import SearchResults from './pages/SearchResults';
import NewRepo from './pages/NewRepo';
import UserProfile from './pages/UserProfile';
import RepoCode from './pages/RepoCode';
import FileView from './pages/FileView';
import AddFile from './pages/AddFile';
import Commits from './pages/Commits';
import CommitDetail from './pages/CommitDetail';
import Branches from './pages/Branches';
import Issues from './pages/Issues';
import NewIssue from './pages/NewIssue';
import IssueDetail from './pages/IssueDetail';
import Pulls from './pages/Pulls';
import NewPull from './pages/NewPull';
import PullDetail from './pages/PullDetail';

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Home />} />
        <Route path="login" element={<Login />} />
        <Route path="register" element={<Register />} />
        <Route path="dashboard" element={<RequireAuth><Dashboard /></RequireAuth>} />
        <Route path="search" element={<SearchResults />} />
        <Route path="repo/new" element={<RequireAuth><NewRepo /></RequireAuth>} />
        <Route path=":username" element={<UserProfile />} />

        <Route path=":username/:repoName" element={<RepoLayout />}>
          <Route index element={<RepoCode />} />
          <Route path="tree/*" element={<RepoCode />} />
          <Route path="blob/*" element={<FileView />} />
          <Route path="add-file" element={<RequireAuth><AddFile /></RequireAuth>} />
          <Route path="commits" element={<Commits />} />
          <Route path="commit/:sha" element={<CommitDetail />} />
          <Route path="branches" element={<Branches />} />
          <Route path="issues" element={<Issues />} />
          <Route path="issues/new" element={<RequireAuth><NewIssue /></RequireAuth>} />
          <Route path="issues/:issueId" element={<IssueDetail />} />
          <Route path="pulls" element={<Pulls />} />
          <Route path="pull/new" element={<RequireAuth><NewPull /></RequireAuth>} />
          <Route path="pull/:prId" element={<PullDetail />} />
        </Route>

        <Route path="*" element={<ErrorPage message="Page not found" />} />
      </Route>
    </Routes>
  );
}
