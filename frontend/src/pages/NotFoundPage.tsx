import React from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowLeft } from 'lucide-react';
import { EmptyState } from '../components/common/EmptyState';
import { Button } from '../components/common/Button';

export const NotFoundPage: React.FC = () => {
  const navigate = useNavigate();

  return (
    <div className="py-12">
      <EmptyState
        title="404 — Page Not Found"
        description="The TestPilot page you requested does not exist."
        action={
          <Button size="sm" onClick={() => navigate('/')}>
            <ArrowLeft className="w-4 h-4" />
            Return to Dashboard
          </Button>
        }
      />
    </div>
  );
};
