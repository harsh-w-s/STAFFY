import axios from "axios";

import { API_BASE_URL } from "../config";

export const getAssignedTasks = async (page = 0) => {
  const token = localStorage.getItem("token");

  const response = await axios.get(
    `${API_BASE_URL}/tasks?page=${page}&size=5`,
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    },
  );

  return response.data;
};

export const getMyTasks = async (page = 0) => {
  const token = localStorage.getItem("token");

  const response = await axios.get(
    `${API_BASE_URL}/tasks/my-tasks?page=${page}&size=5`,
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    },
  );

  return response.data;
};

export const createTask = async (taskData) => {
  const token = localStorage.getItem("token");

  const response = await axios.post(`${API_BASE_URL}/tasks`, taskData, {
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });

  return response.data;
};

export const updateTaskStatus = async (taskId, status) => {
  const token = localStorage.getItem("token");

  const response = await axios.patch(
    `${API_BASE_URL}/tasks/${taskId}/status`,
    { status },
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    },
  );

  return response.data;
};

export const getTaskById = async (taskId) => {
  const token = localStorage.getItem("token");

  const response = await axios.get(`${API_BASE_URL}/tasks/${taskId}`, {
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });

  return response.data;
};

export const getComments = async (taskId) => {
  const token = localStorage.getItem("token");

  const response = await axios.get(`${API_BASE_URL}/tasks/${taskId}/comments`, {
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });

  return response.data;
};

export const addComments = async (taskId, content) => {
  const token = localStorage.getItem("token");

  const response = await axios.post(
    `${API_BASE_URL}/tasks/${taskId}/comments`,
    { content },
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    },
  );

  return response.data;
};
