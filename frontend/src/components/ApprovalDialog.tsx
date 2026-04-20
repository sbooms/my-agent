import React from "react";
import { PendingApproval } from "../types";

interface Props {
  approval: PendingApproval;
  onApprove: () => void;
  onReject: () => void;
}

const ApprovalDialog: React.FC<Props> = ({ approval, onApprove, onReject }) => {
  return (
    <div className="approval-overlay" data-testid="approval-dialog">
      <div className="approval-dialog">
        <h3>승인이 필요합니다</h3>
        <p style={{ marginBottom: 12 }}>{approval.description}</p>
        <div className="tool-info">
          <strong>도구:</strong> {approval.tool_name}
          {"\n\n"}
          <strong>파라미터:</strong>
          {"\n"}
          {JSON.stringify(approval.arguments, null, 2)}
        </div>
        <div className="approval-buttons">
          <button
            className="reject-btn"
            onClick={onReject}
            data-testid="approval-reject-btn"
          >
            거부
          </button>
          <button
            className="approve-btn"
            onClick={onApprove}
            data-testid="approval-approve-btn"
          >
            승인
          </button>
        </div>
      </div>
    </div>
  );
};

export default ApprovalDialog;
