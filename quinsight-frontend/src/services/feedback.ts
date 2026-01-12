/**
 * Feedback Service
 * 
 * Handles like/dislike feedback API calls
 */

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 
  'https://ohpke1zorh.execute-api.us-west-2.amazonaws.com/prod';

// Helper function to get headers with Azure AD bearer token
async function getAuthHeaders(): Promise<Record<string, string>> {
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
  };
  
  try {
    const { getAccessToken } = await import('./auth');
    const token = await getAccessToken();
    
    if (token) {
      headers['Authorization'] = `Bearer ${token}`;
    } else {
      console.warn('No access token available for feedback request');
    }
  } catch (error) {
    console.error('Error getting access token:', error);
  }
  
  return headers;
}

// Helper function to get active role name
async function getActiveRoleName(): Promise<string | null> {
  try {
    const { getSelectedRole } = await import('./auth');
    const selectedRole = getSelectedRole();
    return selectedRole ? selectedRole.name : null;
  } catch (error) {
    console.error('Error getting active role name:', error);
    return null;
  }
}

// Feedback request interfaces
export interface CreateFeedbackRequest {
  feedback: 'like' | 'dislike';
  question: string;
  query: string;
  data: Array<Record<string, any>>;
  activeRole: string;
  visualization?: any;
  insights?: string;
}

export interface UpdateFeedbackRequest {
  feedback: 'like' | 'dislike';
  activeRole: string;
}

export interface DeleteFeedbackRequest {
  activeRole: string;
}

// Feedback response interfaces
export interface FeedbackResponse {
  feedback_id?: string;
  message: string;
  activeRole: string;
}

export interface FeedbackError {
  error: string;
  message: string;
  reason?: string;
}

/**
 * Create a new feedback entry (POST /feedback)
 */
export async function createFeedback(request: CreateFeedbackRequest): Promise<FeedbackResponse> {
  try {
    const headers = await getAuthHeaders();
    const url = `${API_BASE_URL}/feedback`;
    
    const response = await fetch(url, {
      method: 'POST',
      headers,
      body: JSON.stringify(request),
    });
    
    if (!response.ok) {
      const errorData: FeedbackError = await response.json();
      throw new Error(errorData.message || `Failed to create feedback: ${response.statusText}`);
    }
    
    const data: FeedbackResponse = await response.json();
    return data;
  } catch (error) {
    console.error('Error creating feedback:', error);
    throw error;
  }
}

/**
 * Update existing feedback (PUT /feedback/{feedback_id})
 */
export async function updateFeedback(
  feedbackId: string,
  request: UpdateFeedbackRequest
): Promise<FeedbackResponse> {
  try {
    const headers = await getAuthHeaders();
    const url = `${API_BASE_URL}/feedback/${feedbackId}`;
    
    const response = await fetch(url, {
      method: 'PUT',
      headers,
      body: JSON.stringify(request),
    });
    
    if (!response.ok) {
      const errorData: FeedbackError = await response.json();
      throw new Error(errorData.message || `Failed to update feedback: ${response.statusText}`);
    }
    
    const data: FeedbackResponse = await response.json();
    return data;
  } catch (error) {
    console.error('Error updating feedback:', error);
    throw error;
  }
}

/**
 * Delete a feedback entry (DELETE /feedback/{feedback_id})
 */
export async function deleteFeedback(
  feedbackId: string,
  activeRole: string
): Promise<FeedbackResponse> {
  try {
    const headers = await getAuthHeaders();
    const url = `${API_BASE_URL}/feedback/${feedbackId}`;
    
    const response = await fetch(url, {
      method: 'DELETE',
      headers,
      body: JSON.stringify({ activeRole }),
    });
    
    if (!response.ok) {
      const errorData: FeedbackError = await response.json();
      throw new Error(errorData.message || `Failed to delete feedback: ${response.statusText}`);
    }
    
    const data: FeedbackResponse = await response.json();
    return data;
  } catch (error) {
    console.error('Error deleting feedback:', error);
    throw error;
  }
}

/**
 * Get active role name (helper for feedback requests)
 */
export { getActiveRoleName };

